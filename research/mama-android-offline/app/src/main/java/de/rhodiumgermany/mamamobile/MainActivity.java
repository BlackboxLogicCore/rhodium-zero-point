package de.rhodiumgermany.mamamobile;

import android.app.Activity;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.content.Intent;
import android.net.Uri;
import android.graphics.Color;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.EditText;
import java.io.File;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

/** Independent on-device native Mama research interface.
 * Every operation is local, explicitly initiated, and fail-closed.
 */
public final class MainActivity extends Activity {
  private static final int PICK_FOLDER=16161;
  private final ExecutorService io=Executors.newSingleThreadExecutor();
  private final Handler ui=new Handler(Looper.getMainLooper());
  private TextView result;
  private EditText goal;
  private OfflineCore core;
  private boolean busy=false;

  interface Job { String run()throws Exception; }
  private void update(String t){result.setText(t);}
  private void job(String title,Job action){
    if(busy)return;busy=true;update(title+"\nAusführung läuft lokal auf diesem Gerät …");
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
  @Override public void onCreate(Bundle saved){
    super.onCreate(saved);
    core=new OfflineCore(this);
    LinearLayout root=new LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(Color.rgb(7,22,17));
    root.setPadding(32,48,32,48);
    ScrollView scroll=new ScrollView(this);scroll.addView(root);
    TextView heading=label(this,"RHODIUM GERMANY\nMAMA MOBILE V2 · PRIVAT",24,Color.rgb(123,234,166));
    heading.setGravity(Gravity.CENTER_HORIZONTAL);root.addView(heading);
    TextView intro=label(this,"Eigenständiger Android-Forschungskern\nLokale SHA-256-Nachweise · Matrix · Policy · Android-Inventur\nKeine Fremd-KI, kein Internet, keine Änderungen an Windows-Boxen.",15,Color.WHITE);
    root.addView(intro);
    button(root,"1 · Original-Kern und Richtlinien prüfen",()->job("Original-Nachweis / Eigene Zustandsprüfung",()->core.runAudit()));
    button(root,"2 · Deterministische Matrix testen",()->job("Android Matrix-Test",()->core.runMatrix()));
    root.addView(label(this,"Mama-Auftrag lokal prüfen",17,Color.rgb(123,234,166)));
    goal=new EditText(this);
    goal.setHint("z. B. LOCAL_SELF_INSPECT oder Matrix Golden");
    goal.setTextColor(Color.WHITE);
    goal.setHintTextColor(Color.GRAY);
    goal.setMinLines(2);
    goal.setMaxLines(5);
    root.addView(goal,new LinearLayout.LayoutParams(-1,-2));
    button(root,"3 · Auftrag gegen Mama-Richtlinien prüfen",()->{
      final String task=goal.getText().toString();
      job("Policy-Klassifizierung (keine automatische Ausführung)",()->core.runPlan(task));
    });
    button(root,"4 · Android-Ordner nur lesend inventarisieren",()->{
      if(busy)return;
      Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
      pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
      startActivityForResult(pick,PICK_FOLDER);
    });
    button(root,"5 · Vorhandenes SafeFlow offline öffnen",()->{
      try{
        Intent open=new Intent(Intent.ACTION_VIEW,Uri.parse("http://127.0.0.1:18631/"));
        open.addCategory(Intent.CATEGORY_BROWSABLE);
        startActivity(open);
        update("Der separat installierte SafeFlow-Prototyp wird im Browser geöffnet. Er benötigt den zuvor eingerichteten Offline-Cache.");
      }catch(Exception e){update("SafeFlow nicht geöffnet: "+e.getClass().getSimpleName());}
    });
    button(root,"6 · Lokale Nachweisdateien anzeigen",()->{
      File folder=new File(getFilesDir(),"research-evidence");
      File[] files=folder.listFiles();
      StringBuilder sb=new StringBuilder("Private Nachweise in Android-App-Speicher:\n");
      if(files==null||files.length==0)sb.append("Noch keine.");
      else for(File f:files)sb.append(f.getName()).append(" · ").append(f.length()).append(" Byte\n");
      update(sb.toString());
    });
    result=label(this,"Bereit. Prüfe zuerst die Originaldaten; alle Ausführungen erfolgen lokal.",14,Color.WHITE);
    result.setTextIsSelectable(true);
    root.addView(result);
    TextView fine=label(this,
      "Forschungsstand: Die ursprünglichen Windows-EXE und der Python-Orchestrator sind dokumentiert, aber auf Android nicht ausführbar. "+
      "Native Funktionen sind eine separate Implementierung, kein identischer vollständiger Mama-Box-Klon. "+
      "C:/D:-Inventur wurde nicht auf Android übertragen. "+
      "Keine Werbeaussage ohne separaten P=0-Nachweis.",12,Color.LTGRAY);
    root.addView(fine);
    setContentView(scroll);
  }
  @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){
    super.onActivityResult(requestCode,resultCode,data);
    if(requestCode!=PICK_FOLDER||resultCode!=RESULT_OK||data==null)return;
    Uri tree=data.getData();if(tree==null){update("Keine Ordnerfreigabe erhalten.");return;}
    try{getContentResolver().takePersistableUriPermission(tree,Intent.FLAG_GRANT_READ_URI_PERMISSION);}
    catch(SecurityException ignored){}
    job("Lesende Android-Ordnerinventur",()->core.scanFolder(tree));
  }
  @Override protected void onDestroy(){
    io.shutdownNow();super.onDestroy();
  }
}
