package de.rhodiumgermany.owneragent;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.security.keystore.KeyProperties;
import android.security.keystore.KeyProtection;
import android.util.Base64;
import android.util.Log;
import java.io.File;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.SecureRandom;
import javax.crypto.Mac;
import javax.crypto.SecretKey;
import javax.crypto.spec.SecretKeySpec;
import java.util.Locale;

// Independent Android foreground agent. Only sends owner-authenticated,
// non-sensitive status OUTBOUND through the private Tailscale HTTPS address.
// No command endpoint, no shell, no customer files, no Mama API calls.
public final class HeartbeatService extends Service {
  static final String ALIAS="RHODIUM_OWNER_AGENT_HMAC_V1";
  static final String ENDPOINT="https://rhodium-germany-tresor.tail33b215.ts.net:8443/report";
  static final String CHANNEL="rhodium_owner_heartbeat_v1";
  private volatile boolean running;
  private Thread thread;

  static boolean hasSecret(android.content.Context c) {
    try {
      KeyStore k=KeyStore.getInstance("AndroidKeyStore");k.load(null);
      if(k.containsAlias(ALIAS))return true;
    }catch(Exception ignored){}
    File f=new File(c.getFilesDir(),"owner.hmac");
    return f.isFile() && f.length()==32;
  }

  static SecretKey loadKey(android.content.Context c) throws Exception {
    KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
    if(!ks.containsAlias(ALIAS)){
      File file=new File(c.getFilesDir(),"owner.hmac");
      byte[] raw=Files.readAllBytes(file.toPath());
      if(raw.length!=32)throw new SecurityException("OWNER_KEY_MISSING");
      try {
        KeyProtection protection=new KeyProtection.Builder(KeyProperties.PURPOSE_SIGN|KeyProperties.PURPOSE_VERIFY)
          .setDigests(KeyProperties.DIGEST_SHA256).build();
        ks.setEntry(ALIAS,new KeyStore.SecretKeyEntry(new SecretKeySpec(raw,"HmacSHA256")),protection);
      }finally{
        java.util.Arrays.fill(raw,(byte)0);
        if(!file.delete())Log.w("RhodiumOwner","One-time key erase failed");
      }
    }
    return (SecretKey)ks.getKey(ALIAS,null);
  }

  @Override public IBinder onBind(Intent intent){return null;}
  @Override public int onStartCommand(Intent intent,int flags,int startId){
    if(running)return START_STICKY;
    try{loadKey(this);}catch(Exception e){
      Log.e("RhodiumOwner","Owner secret not enrolled",e);stopSelf();return START_NOT_STICKY;
    }
    if(Build.VERSION.SDK_INT>=26){
      NotificationChannel ch=new NotificationChannel(CHANNEL,"Rhodium Eigentümer-Agent",NotificationManager.IMPORTANCE_LOW);
      getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }
    Notification.Builder note=Build.VERSION.SDK_INT>=26?new Notification.Builder(this,CHANNEL):new Notification.Builder(this);
    note.setContentTitle("Rhodium Eigentümer-Agent")
       .setContentText("Tailscale · gesicherter ausgehender Status")
       .setSmallIcon(android.R.drawable.stat_sys_upload);
    startForeground(16162,note.build());
    getSharedPreferences("agent",0).edit().putBoolean("enabled",true).apply();
    running=true; thread=new Thread(this::loop,"RhodiumHeartbeat");thread.start();
    return START_STICKY;
  }
  private void loop(){
    while(running){
      try{
        SecretKey key=loadKey(this);
        byte[] nonceBytes=new byte[16];new SecureRandom().nextBytes(nonceBytes);
        String nonce=MainActivity.hex(nonceBytes).toLowerCase(Locale.ROOT);
        String ts=Long.toString(System.currentTimeMillis()/1000L);
        String body="{\"service\":\"RHODIUM_ANDROID_OWNER_AGENT_V1\",\"mode\":\"READ_ONLY\",\"status\":\"ONLINE\",\"device_fp\":\""+MainActivity.identity()+"\"}";
        byte[] msg=body.getBytes(StandardCharsets.UTF_8);
        byte[] digest=MessageDigest.getInstance("SHA-256").digest(msg);
        String canonical="RHODIUM_OWNER_HEARTBEAT_V1\nPOST\n/report\n"+ts+"\n"+nonce+"\n"+
          Base64.encodeToString(digest,Base64.NO_WRAP);
        Mac mac=Mac.getInstance("HmacSHA256");
        mac.init(key);
        String sig=Base64.encodeToString(mac.doFinal(canonical.getBytes(StandardCharsets.UTF_8)),Base64.NO_WRAP);
        HttpsURLConnection connection=(HttpsURLConnection)new URL(ENDPOINT).openConnection();
        try{
          connection.setConnectTimeout(5000);connection.setReadTimeout(5000);
          connection.setRequestMethod("POST");connection.setDoOutput(true);
          connection.setRequestProperty("Content-Type","application/json");
          connection.setRequestProperty("X-Rhodium-Date",ts);
          connection.setRequestProperty("X-Rhodium-Nonce",nonce);
          connection.setRequestProperty("X-Rhodium-Signature",sig);
          connection.setFixedLengthStreamingMode(msg.length);
          try(java.io.OutputStream out=connection.getOutputStream()){out.write(msg);}
          int response=connection.getResponseCode();
          getSharedPreferences("agent",0).edit()
             .putString("last_status",response==200?"PASS":"HTTP_"+response)
             .putLong("last_attempt",System.currentTimeMillis()).apply();
        }finally{connection.disconnect();}
      }catch(Exception e){
        getSharedPreferences("agent",0).edit()
           .putString("last_status","RETRY_"+e.getClass().getSimpleName())
           .putLong("last_attempt",System.currentTimeMillis()).apply();
      }
      try{Thread.sleep(25000);}catch(InterruptedException ignored){Thread.currentThread().interrupt();break;}
    }
  }
  @Override public void onDestroy(){
    running=false;if(thread!=null)thread.interrupt();
    getSharedPreferences("agent",0).edit().putBoolean("enabled",false).apply();
    super.onDestroy();
  }
}
