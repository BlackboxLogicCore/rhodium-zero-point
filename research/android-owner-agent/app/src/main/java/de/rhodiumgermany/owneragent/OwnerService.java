package de.rhodiumgermany.owneragent;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.os.Build;
import android.os.IBinder;
import android.content.Intent;
import android.util.Base64;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.FileInputStream;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.KeyFactory;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

// A deliberately narrow agent: no shell, file readout, arbitrary commands,
// filesystem browsing, updates, uploads, or access to Mama's internal state.
// Only an ECDSA owner-signed /health request over private Tailscale can pass.
public final class OwnerService extends Service {
  private volatile boolean running;
  private Thread thread;
  private ServerSocket server;
  private PublicKey ownerKey;
  private final Map<String,Long> seen=new HashMap<>();
  static final int PORT=18161;
  static final String CHANNEL="rhodium_owner_agent_v1";

  @Override public IBinder onBind(Intent intent){return null;}
  @Override public int onStartCommand(Intent intent,int flags,int startId){
    if(running)return START_STICKY;
    try {
      File ownerFile=new File(getFilesDir(),"owner.der");
      byte[] raw=Files.readAllBytes(ownerFile.toPath());
      if(raw.length<40||raw.length>4096)throw new SecurityException("OWNER_KEY_INVALID");
      ownerKey=KeyFactory.getInstance("EC").generatePublic(new X509EncodedKeySpec(raw));
    }catch(Exception ex){stopSelf();return START_NOT_STICKY;}
    if(Build.VERSION.SDK_INT>=26){
      NotificationChannel ch=new NotificationChannel(CHANNEL,"Rhodium Eigentümer-Agent",NotificationManager.IMPORTANCE_LOW);
      getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }
    Notification.Builder note=Build.VERSION.SDK_INT>=26
      ?new Notification.Builder(this,CHANNEL):new Notification.Builder(this);
    note.setContentTitle("Rhodium Eigentümer-Agent")
        .setContentText("Private VPN-Verbindung · signierte Statusabfragen")
        .setSmallIcon(android.R.drawable.stat_sys_upload);
    startForeground(16161,note.build());
    running=true;
    thread=new Thread(this::runLoop,"RhodiumOwnerAgent");
    thread.start();
    return START_STICKY;
  }
  private InetAddress tailscaleAddress(){
    try {
      NetworkInterface vpn=NetworkInterface.getByName("tun0");
      if(vpn==null||!vpn.isUp())return null;
      Enumeration<InetAddress> addrs=vpn.getInetAddresses();
      while(addrs.hasMoreElements()){
        InetAddress ip=addrs.nextElement();
        if(ip instanceof Inet4Address){
          byte[] b=ip.getAddress();
          int first=b[0]&255, second=b[1]&255;
          if(first==100&&second>=64&&second<=127)return ip;
        }
      }
    }catch(Exception ignored){}
    return null;
  }
  private void runLoop(){
    while(running){
      InetAddress ip=tailscaleAddress();
      if(ip==null){nap(1500);continue;}
      try(ServerSocket listener=new ServerSocket()){
        server=listener;
        listener.setReuseAddress(false);
        listener.bind(new InetSocketAddress(ip,PORT),5);
        listener.setSoTimeout(2000);
        while(running){
          try(Socket socket=listener.accept()){
            socket.setSoTimeout(3000);
            handle(socket);
          }catch(java.net.SocketTimeoutException ignored){}
        }
      }catch(Exception ignored){nap(2000);}finally{server=null;}
    }
  }
  private static void nap(int ms){try{Thread.sleep(ms);}catch(InterruptedException ignored){Thread.currentThread().interrupt();}}
  private static String boundedLine(BufferedReader r,int max) throws java.io.IOException {
    StringBuilder b=new StringBuilder();
    while(b.length()<max){
      int ch=r.read();if(ch<0)return b.length()==0?null:b.toString();
      if(ch=='\n')return b.toString().replace("\r","");
      b.append((char)ch);
    }
    throw new java.io.IOException("Header too long");
  }
  private boolean valid(String path,Map<String,String> headers){
    if(!"/health".equals(path))return false;
    try {
      String date=headers.get("x-rhodium-date"),nonce=headers.get("x-rhodium-nonce"),
             signed=headers.get("x-rhodium-signature");
      if(date==null||nonce==null||signed==null||!nonce.matches("[a-fA-F0-9]{32}"))return false;
      long t=Long.parseLong(date),now=System.currentTimeMillis()/1000;
      if(Math.abs(now-t)>30)return false;
      synchronized(seen) {
        seen.entrySet().removeIf(e->now-e.getValue()>65);
        if(seen.containsKey(nonce))return false;
        String msg="RHODIUM-OWNER-V1\nGET\n/health\n"+date+"\n"+nonce;
        Signature verify=Signature.getInstance("SHA256withECDSA");
        verify.initVerify(ownerKey);
        verify.update(msg.getBytes(StandardCharsets.UTF_8));
        if(!verify.verify(Base64.decode(signed,Base64.DEFAULT)))return false;
        seen.put(nonce,now);
      }
      return true;
    }catch(Exception ex){return false;}
  }
  private void handle(Socket socket){
    try{
      BufferedReader r=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.US_ASCII));
      BufferedWriter out=new BufferedWriter(new OutputStreamWriter(socket.getOutputStream(),StandardCharsets.US_ASCII));
      String first=boundedLine(r,1024);
      if(first==null){return;}
      String[] f=first.split(" ");
      String path=f.length>1?f[1]:"";
      boolean isGet=f.length==3&&"GET".equals(f[0])&&"HTTP/1.1".equals(f[2]);
      Map<String,String> headers=new HashMap<>();
      for(int i=0;i<24;i++){
        String line=boundedLine(r,1024);
        if(line==null||line.isEmpty())break;
        int colon=line.indexOf(':');
        if(colon>0)headers.put(line.substring(0,colon).toLowerCase(Locale.ROOT).trim(),line.substring(colon+1).trim());
      }
      boolean good=isGet&&valid(path,headers);
      String body=good
        ?"{\"service\":\"RHODIUM_ANDROID_OWNER_AGENT_V1\",\"status\":\"PASS_OWNER_SIGNATURE\",\"type\":\"READ_ONLY\"}"
        :"{\"error\":\"FORBIDDEN\"}";
      byte[] data=body.getBytes(StandardCharsets.UTF_8);
      out.write(good?"HTTP/1.1 200 OK\r\n":"HTTP/1.1 403 Forbidden\r\n");
      out.write("Content-Type: application/json\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nContent-Length: "+data.length+"\r\nConnection: close\r\n\r\n");
      out.write(body);out.flush();
    }catch(Exception ignored){}
  }
  @Override public void onDestroy(){
    running=false;
    try{if(server!=null)server.close();}catch(Exception ignored){}
    if(thread!=null)thread.interrupt();
    super.onDestroy();
  }
}
