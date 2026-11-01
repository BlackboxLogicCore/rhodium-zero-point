package de.rhodiumgermany.owneragent;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.content.Context;
import android.content.SharedPreferences;
import android.app.PendingIntent;
import android.os.Build;
import android.os.IBinder;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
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
  private volatile HttpsURLConnection activeConnection;
  private final Object statusLock = new Object();
  private final Handler ticker = new Handler(Looper.getMainLooper());
  private String lastNotificationText = "";
  private static final HeartbeatSession SESSION = new HeartbeatSession();
  private final Runnable refresh = new Runnable() {
    @Override public void run() {
      synchronized (statusLock) {
        if (!running) return;
        refreshNotification();
        ticker.postDelayed(this, 2000);
      }
    }
  };

  static HeartbeatStatus.Snapshot currentStatus(Context context) {
    SharedPreferences p = context.getSharedPreferences("agent", 0);
    return SESSION.snapshot(p.getBoolean("enabled", false), SystemClock.elapsedRealtime());
  }

  private Notification notification(HeartbeatStatus.Snapshot state) {
    Notification.Builder note = Build.VERSION.SDK_INT >= 26
        ? new Notification.Builder(this, CHANNEL) : new Notification.Builder(this);
    PendingIntent open = PendingIntent.getActivity(this, 0,
        new Intent(this, MainActivity.class), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    return note.setContentTitle("Rhodium Eigentümer-Agent")
        .setContentText(state.headline())
        .setStyle(new Notification.BigTextStyle().bigText(state.details()))
        .setSmallIcon(R.drawable.ic_owner_status)
        .setContentIntent(open).setOngoing(true).setOnlyAlertOnce(true).build();
  }

  // Caller holds statusLock: a result arriving after stop cannot recreate a notification.
  private void refreshNotification() {
    HeartbeatStatus.Snapshot state = currentStatus(this);
    String text = state.details();
    if (text.equals(lastNotificationText)) return;
    getSystemService(NotificationManager.class).notify(16162, notification(state));
    lastNotificationText = text;
  }

  private boolean record(String result, long timestamp) {
    synchronized (statusLock) {
      if (!running) return false;
      if (!SESSION.record(result, timestamp, SystemClock.elapsedRealtime())) return false;
      SharedPreferences.Editor edit = getSharedPreferences("agent", 0).edit()
          .putString("last_status", result).putLong("last_attempt", timestamp);
      if ("PASS".equals(result)) edit.putLong("last_success", timestamp);
      edit.apply();
      refreshNotification();
      return true;
    }
  }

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
    getSharedPreferences("agent",0).edit().putBoolean("enabled",true)
       .putBoolean("service_running",true).putString("last_status","WAITING")
       .putLong("last_attempt",0).apply();
    SESSION.start(getSharedPreferences("agent",0).getLong("last_success",0));
    running=true;
    startForeground(16162,notification(currentStatus(this)));
    lastNotificationText=currentStatus(this).details();
    ticker.post(refresh);
    thread=new Thread(this::loop,"RhodiumHeartbeat");thread.start();
    return START_STICKY;
  }
  private void loop(){
    while(running){
      try{
        if (!record("SENDING", System.currentTimeMillis())) break;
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
        synchronized (statusLock) {
          if (!running) { connection.disconnect(); break; }
          activeConnection=connection;
        }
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
          record(response==200?"PASS":"HTTP_"+response,System.currentTimeMillis());
        }finally{connection.disconnect();activeConnection=null;}
      }catch(Exception e){
        record("RETRY_"+e.getClass().getSimpleName(),System.currentTimeMillis());
      }
      try{Thread.sleep(25000);}catch(InterruptedException ignored){Thread.currentThread().interrupt();break;}
    }
  }
  @Override public void onDestroy(){
    HttpsURLConnection connection;
    synchronized (statusLock) {
      running=false;
      SESSION.stop();
      getSharedPreferences("agent",0).edit().putBoolean("service_running",false).apply();
      ticker.removeCallbacks(refresh);
      connection=activeConnection;
      stopForeground(STOP_FOREGROUND_REMOVE);
    }
    if(thread!=null)thread.interrupt();
    if(connection!=null)connection.disconnect();
    super.onDestroy();
  }
}
