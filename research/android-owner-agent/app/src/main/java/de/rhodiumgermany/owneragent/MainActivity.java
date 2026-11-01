package de.rhodiumgermany.owneragent;

import android.app.Activity;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.Manifest;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.graphics.Color;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.File;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.spec.ECGenParameterSpec;

public final class MainActivity extends Activity {
  private TextView status;
  private TextView connectionStatus;
  private final Handler refreshHandler=new Handler(Looper.getMainLooper());
  private final Runnable refreshStatus=new Runnable(){
    @Override public void run(){
      if(connectionStatus!=null)connectionStatus.setText(HeartbeatService.currentStatus(MainActivity.this).details());
      refreshHandler.postDelayed(this,1000);
    }
  };
  private static final String ID_ALIAS="RHODIUM_ANDROID_DEVICE_P256_V1";
  static String hex(byte[] b) {
    StringBuilder s=new StringBuilder();
    for(byte v:b) s.append(String.format(java.util.Locale.ROOT,"%02X",v&255));
    return s.toString();
  }
  static String identity() throws Exception {
    KeyStore ks=KeyStore.getInstance("AndroidKeyStore");
    ks.load(null);
    if(!ks.containsAlias(ID_ALIAS)){
      KeyPairGenerator generator=KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC,"AndroidKeyStore");
      KeyGenParameterSpec spec=new KeyGenParameterSpec.Builder(ID_ALIAS,
        KeyProperties.PURPOSE_SIGN|KeyProperties.PURPOSE_VERIFY)
        .setAlgorithmParameterSpec(new ECGenParameterSpec("secp256r1"))
        .setDigests(KeyProperties.DIGEST_SHA256).build();
      generator.initialize(spec);
      generator.generateKeyPair();
    }
    byte[] pub=ks.getCertificate(ID_ALIAS).getPublicKey().getEncoded();
    return hex(MessageDigest.getInstance("SHA-256").digest(pub));
  }
  @Override public void onCreate(Bundle state){
    super.onCreate(state);
    LinearLayout v=new LinearLayout(this); v.setOrientation(LinearLayout.VERTICAL);
    v.setPadding(40,48,40,48);v.setBackgroundColor(Color.rgb(7,24,18));
    ScrollView sc=new ScrollView(this);sc.addView(v);
    TextView head=new TextView(this);head.setText("RHODIUM GERMANY\nEigener Android Owner-Agent");
    head.setTextColor(Color.rgb(117,234,161));head.setTextSize(24);head.setGravity(Gravity.CENTER_HORIZONTAL);v.addView(head);
    status=new TextView(this);status.setTextColor(Color.WHITE);status.setTextSize(16);
    status.setPadding(0,32,0,32);v.addView(status);
    boolean enrolled=HeartbeatService.hasSecret(this);
    try{
      status.setText("Forschungsagent V1\n"+
       "Geräte-Fingerabdruck (SHA-256):\n"+identity()+"\n\n"+
       "Eigentümer-Schlüssel: "+(enrolled?"VORHANDEN":"FEHLT")+
       "\nNur VPN · signierte Statusmeldungen · kein Root · keine Shell\n"+
       "Keine Freigabe der Mama-Box für fremde Systeme.");
    }catch(Exception ex){status.setText("KEYSTORE FEHLER: "+ex.getClass().getSimpleName());enrolled=false;}
    connectionStatus=new TextView(this);connectionStatus.setTextColor(Color.WHITE);
    connectionStatus.setTextSize(16);connectionStatus.setPadding(0,12,0,24);v.addView(connectionStatus);
    Button start=new Button(this);start.setText("Eigentümer-Agent starten");start.setEnabled(enrolled);
    v.addView(start);
    start.setOnClickListener(w->{
      if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){
        requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},14);
      }
      Intent intent=new Intent(this,HeartbeatService.class);
      if(Build.VERSION.SDK_INT>=26)startForegroundService(intent);else startService(intent);
      connectionStatus.setText("Start angefordert. Warte auf das Ergebnis des Statusdienstes.");
    });
    Button stop=new Button(this);stop.setText("Eigentümer-Agent stoppen");v.addView(stop);
    stop.setOnClickListener(w->{getSharedPreferences("agent",0).edit().putBoolean("enabled",false).apply();stopService(new Intent(this,HeartbeatService.class));connectionStatus.setText(HeartbeatService.currentStatus(this).details());});
    setContentView(sc);
  }
  @Override protected void onResume(){super.onResume();refreshHandler.post(refreshStatus);}
  @Override protected void onPause(){refreshHandler.removeCallbacks(refreshStatus);super.onPause();}
}
