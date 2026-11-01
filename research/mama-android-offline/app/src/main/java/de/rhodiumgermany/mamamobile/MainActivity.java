package de.rhodiumgermany.mamamobile;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.content.Intent;
import android.net.Uri;
import android.graphics.Color;
import android.view.Gravity;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.text.InputType;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.EditText;
import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Arrays;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Offline research companion with owner-initiated file operations only. */
public final class MainActivity extends Activity {
  private static final int PICK_FOLDER=16161, PICK_ENCRYPT=16162,
    PICK_DECRYPT=16163,SAVE_FILE=16164,SAVE_EVIDENCE=16165;
  private final ExecutorService io=Executors.newSingleThreadExecutor();
  private final Handler ui=new Handler(Looper.getMainLooper());
  private TextView result;
  private EditText goal;
  private EditText password;
  private OfflineCore core;
  private volatile boolean busy=false;
  private byte[] pendingInput,pendingOutput;
  private String pendingOperation;

  interface Job { String run()throws Exception; }
  private void update(String t){result.setText(t);}
  private void job(String title,Job action){
    if(busy){update("Ein lokaler Prüflauf ist bereits aktiv.");return;}
    busy=true;update(title+"\nAusführung läuft lokal auf diesem Gerät …");
    io.execute(()->{
      String msg;
      try{msg=action.run();}catch(Throwable ex){msg="BLOCKED / FAIL-CLOSED\n"+ex.getClass().getSimpleName()+": "+ex.getMessage();}
      final String output=msg;
      ui.post(()->{busy=false;update(title+"\n\n"+output);});
    });
  }
  private static TextView label(Activity a,String text,int size,int color){
    TextView view=new TextView(a);
    view.setText(text);view.setTextSize(size);view.setTextColor(color);
    view.setPadding(0,10,0,10);
    return view;
  }
  private Button button(LinearLayout layout,String title,Runnable runnable){
    Button b=new Button(this);b.setText(title);b.setAllCaps(false);
    layout.addView(b,new LinearLayout.LayoutParams(-1,-2));
    b.setOnClickListener(v->runnable.run());
    return b;
  }
  private void documentPick(int request){
    if(busy)return;
    Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);
    intent.setType("*/*");
    intent.addCategory(Intent.CATEGORY_OPENABLE);
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    startActivityForResult(intent,request);
  }
  private void savePick(int request,String name,String mime){
    Intent create=new Intent(Intent.ACTION_CREATE_DOCUMENT);
    create.setType(mime);
    create.addCategory(Intent.CATEGORY_OPENABLE);
    create.putExtra(Intent.EXTRA_TITLE,name);
    create.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
    startActivityForResult(create,request);
  }
  @Override public void onCreate(Bundle saved){
    super.onCreate(saved);
    core=new OfflineCore(this);
    LinearLayout root=new LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(Color.rgb(7,22,17));
    root.setPadding(32,48,32,48);
    ScrollView scroll=new ScrollView(this);scroll.addView(root);
    TextView heading=label(this,"RHODIUM GERMANY\nMAMA MOBILE · PRIVAT V2",23,Color.rgb(123,234,166));
    heading.setGravity(Gravity.CENTER_HORIZONTAL);root.addView(heading);
    root.addView(label(this,
      "Eigenständiger, offlinefähiger Forschungsbaustein.\n"+
      "Originale SHA-256 · deterministische Matrix · Richtlinien · geschützte Dateien · Nachweisexport.\n"+
      "Kein Internetrecht, keine fremde KI, keine Windows-Box-Änderungen.",15,Color.WHITE));
    button(root,"1 · Original-Kern / Richtlinien SHA-256 prüfen",()->job("Original-Nachweis",()->core.runAudit()));
    button(root,"2 · Android-Matrix: Roundtrip testen",()->job("Android Matrix",()->core.runMatrix()));
    root.addView(label(this,"Lokalen Mama-Auftrag klassifizieren (nicht ausführen)",17,Color.rgb(123,234,166)));
    goal=new EditText(this);
    goal.setHint("z. B. LOCAL_SELF_INSPECT");
    goal.setTextColor(Color.WHITE);goal.setHintTextColor(Color.GRAY);
    goal.setSingleLine(false);goal.setMinLines(2);goal.setMaxLines(4);
    goal.setText("LOCAL_SELF_INSPECT");
    root.addView(goal,new LinearLayout.LayoutParams(-1,-2));
    button(root,"3 · Auftrag gegen Richtlinien prüfen",()->{
      final String task=goal.getText().toString();
      job("Policy-Klassifizierung",()->core.runPlan(task));
    });
    button(root,"4 · Android-Ordner ausschließlich lesend prüfen",()->{
      if(busy)return;
      Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
      pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
      startActivityForResult(pick,PICK_FOLDER);
    });
    root.addView(label(this,"Lokale Dateisicherung (AES-256-GCM)",17,Color.rgb(123,234,166)));
    password=new EditText(this);
    password.setHint("Eigenes Kennwort · mindestens 12 Zeichen");
    password.setTextColor(Color.WHITE);
    password.setHintTextColor(Color.GRAY);
    password.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
    root.addView(password,new LinearLayout.LayoutParams(-1,-2));
    button(root,"5 · Datei lokal verschlüsseln",()->documentPick(PICK_ENCRYPT));
    button(root,"6 · Rhodium-Paket entschlüsseln",()->documentPick(PICK_DECRYPT));
    button(root,"7 · Kryptografie-Selbsttest (8 Fälle)",()->job("AES-256-GCM / Negative Tests",()->core.runNativeCryptoTest()));
    button(root,"8 · Nachweise als ZIP lokal sichern",()->savePick(SAVE_EVIDENCE,
      "RHODIUM-MAMA-ANDROID-NACHWEISE.zip","application/zip"));
    button(root,"9 · Nachweise anzeigen",()->{
      File folder=new File(getFilesDir(),"research-evidence");
      File[] files=folder.listFiles((dir,n)->n.endsWith(".json"));
      StringBuilder sb=new StringBuilder("Private, lokal gespeicherte Nachweise:\n");
      if(files==null||files.length==0)sb.append("Noch keine.");
      else for(File f:files)sb.append(f.getName()).append(" · ").append(f.length()).append(" Byte\n");
      update(sb.toString());
    });
    button(root,"10 · Separate Mobile SafeFlow öffnen",()->{
      try{
        Intent open=new Intent(Intent.ACTION_VIEW,Uri.parse("http://127.0.0.1:18631/"));
        open.addCategory(Intent.CATEGORY_BROWSABLE);
        startActivity(open);
        update("Die zuvor installierte SafeFlow-Web-App öffnet separat aus ihrem Offline-Cache.");
      }catch(Exception e){update("Separates SafeFlow nicht erreichbar: "+e.getClass().getSimpleName());}
    });
    result=label(this,"Bereit. Alles lokal auf dem Android-Gerät.",15,Color.WHITE);
    result.setTextIsSelectable(true);root.addView(result);
    root.addView(label(this,
      "Private Forschung V2. Das native Paketformat RGMPKT02 ist NICHT als kompatibel mit "+
      "der bisherigen Browser-SafeFlow-Version nachgewiesen. "+
      "Windows-EXE/Python-Orchestrator und vollständige Windows-Mama-Funktionen sind nicht portiert. "+
      "P=0 ist eine Nichtverschlechterungsregel, keine pauschal bewiesene Fehlerwahrscheinlichkeit.",12,Color.LTGRAY));
    setContentView(scroll);
    if(!getPreferences(0).getBoolean("v2_acceptance_pass",false)){
      job("Automatische Erstabnahme auf diesem Handy",()->{
        String report=core.runFullAcceptance();
        if(report.contains("Forschungsabnahme: PASS")){
          getPreferences(0).edit().putBoolean("v2_acceptance_pass",true).apply();
        }
        return report;
      });
    }
  }
  private void resetPending(){
    if(pendingInput!=null)Arrays.fill(pendingInput,(byte)0);
    if(pendingOutput!=null)Arrays.fill(pendingOutput,(byte)0);
    pendingInput=null;pendingOutput=null;pendingOperation=null;
  }
  @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){
    super.onActivityResult(requestCode,resultCode,data);
    if(resultCode!=RESULT_OK||data==null||data.getData()==null){
      if(requestCode==SAVE_FILE)resetPending();
      return;
    }
    Uri uri=data.getData();
    if(requestCode==PICK_FOLDER){
      try{getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);}
      catch(SecurityException ignored){}
      job("Lesende Android-Inventur",()->core.scanFolder(uri));
      return;
    }
    if(requestCode==SAVE_EVIDENCE){
      job("Lokaler ZIP-Nachweisexport",()->core.exportEvidence(uri));
      return;
    }
    if(requestCode==PICK_ENCRYPT||requestCode==PICK_DECRYPT){
      if(busy)return;
      final boolean encrypt=(requestCode==PICK_ENCRYPT);
      final char[] secret=password.getText().toString().toCharArray();
      password.getText().clear();
      if(secret.length<12){Arrays.fill(secret,'\0');update("Kennwort zu kurz: mindestens 12 Zeichen.");return;}
      job(encrypt?"Lokales Verpacken":"Lokales Entpacken",()->{
        try{
          byte[] input;
          try(InputStream in=getContentResolver().openInputStream(uri)){
            if(in==null)throw new IllegalStateException("EINGABEDATEI_NICHT_LESBAR");
            input=OfflineCore.readAll(in,PortableSafeFlow.MAX_PLAINTEXT+128);
          }
          byte[] output=encrypt?PortableSafeFlow.pack(input,secret):PortableSafeFlow.unpack(input,secret);
          resetPending();
          pendingInput=input;
          pendingOutput=output;
          pendingOperation=encrypt?"ENCRYPT":"DECRYPT";
          ui.post(()->savePick(SAVE_FILE,
            encrypt?"RHODIUM-Paket.rgm":"RHODIUM-Wiederhergestellt.bin",
            "application/octet-stream"));
          return "Verschlüsselung/Wiederherstellung vorbereitet.\nWähle einen Speicherort; die Datei bleibt lokal.";
        }finally{Arrays.fill(secret,'\0');}
      });
      return;
    }
    if(requestCode==SAVE_FILE){
      if(pendingOutput==null||pendingInput==null||pendingOperation==null){
        update("Speicherzustand abgebrochen. Keine Datei geschrieben.");return;
      }
      job("Datei lokal speichern",()->{
        try{
          try(OutputStream out=getContentResolver().openOutputStream(uri,"w")){
            if(out==null)throw new IllegalStateException("SPEICHERORT_NICHT_BESCHREIBBAR");
            out.write(pendingOutput);out.flush();
          }
          String proof=core.recordFileResult(pendingOperation,pendingInput,pendingOutput);
          return "Datei auf dem Handy gespeichert.\n"+proof;
        }finally{resetPending();}
      });
    }
  }
  @Override protected void onDestroy(){
    io.shutdownNow();resetPending();super.onDestroy();
  }
}
