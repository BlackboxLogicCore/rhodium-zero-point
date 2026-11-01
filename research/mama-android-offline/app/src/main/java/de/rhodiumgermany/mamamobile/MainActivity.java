package de.rhodiumgermany.mamamobile;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.EditText;
import android.widget.Toast;
import android.text.InputType;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONObject;

/** Private Android conversation UI; no third-party libraries or Internet permission.
 * Use owner-selected files only; no device-wide scans, remote commands or uploads.
 */
public final class MainActivity extends Activity {
  private static final int PICK_FOLDER=17161;
  private final ExecutorService queue=Executors.newSingleThreadExecutor();
  private ScrollView transcriptScroll;
  private LinearLayout transcript;
  private EditText editor;
  private Button send;
  private OfflineCore core;
  private OwnerConversationEngine agent;
  private boolean busy=false;

  private int green=Color.rgb(115,231,163),white=Color.WHITE,muted=Color.rgb(179,190,185);
  private GradientDrawable rounded(int color){
    GradientDrawable d=new GradientDrawable();
    d.setColor(color);d.setCornerRadius(26);return d;
  }
  private TextView text(String s,int size,int color){
    TextView view=new TextView(this);
    view.setText(s);view.setTextSize(size);view.setTextColor(color);view.setTextIsSelectable(true);
    return view;
  }
  private void bubble(String speaker,String msg){
    boolean owner="owner".equals(speaker);
    LinearLayout lane=new LinearLayout(this);
    lane.setPadding(12,10,12,10);
    lane.setGravity(owner?Gravity.RIGHT:Gravity.LEFT);
    TextView item=text(msg,16,white);
    item.setBackground(rounded(owner?Color.rgb(23,91,62):Color.rgb(24,45,38)));
    item.setPadding(22,18,22,18);
    LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(
      -2,LinearLayout.LayoutParams.WRAP_CONTENT);
    lp.width=(int)(getResources().getDisplayMetrics().widthPixels*0.82);
    lane.addView(item,lp);
    transcript.addView(lane);
    transcriptScroll.post(()->transcriptScroll.fullScroll(View.FOCUS_DOWN));
  }
  private void runBackground(Runnable work){
    if(busy)return;busy=true;send.setEnabled(false);
    queue.execute(()->{
      try{work.run();}
      finally{runOnUiThread(()->{busy=false;send.setEnabled(true);});}
    });
  }
  private void sendMessage(String prompt){
    if(prompt.trim().isEmpty())return;
    editor.setText("");
    ((InputMethodManager)getSystemService(Context.INPUT_METHOD_SERVICE))
      .hideSoftInputFromWindow(editor.getWindowToken(),0);
    bubble("owner",prompt.trim());
    runBackground(()->{
      String reply;
      try{reply=agent.handle(prompt);}
      catch(Exception e){reply="BLOCKED: "+e.getClass().getSimpleName()+
        ". Der Auftrag wurde nicht extern ausgeführt. Gehe zu den lokalen Nachweisen.";}
      String result=reply;
      runOnUiThread(()->bubble("mama",result));
    });
  }
  private void inspectFolder(){
    Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
    pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
    startActivityForResult(pick,PICK_FOLDER);
  }
  @Override public void onCreate(Bundle state){
    super.onCreate(state);
    core=new OfflineCore(this);
    LinearLayout root=new LinearLayout(this);
    root.setBackgroundColor(Color.rgb(5,20,15));
    root.setOrientation(LinearLayout.VERTICAL);

    LinearLayout title=new LinearLayout(this);
    title.setOrientation(LinearLayout.VERTICAL);
    title.setPadding(28,34,28,18);
    TextView h=text("RHODIUM MAMA · OWNER",21,green);
    h.setTypeface(Typeface.DEFAULT,Typeface.BOLD);title.addView(h);
    title.addView(text("Eigenständig · Privat · Offline · Keine fremde KI",13,muted));
    root.addView(title);

    transcriptScroll=new ScrollView(this);
    transcriptScroll.setFillViewport(true);
    transcript=new LinearLayout(this);
    transcript.setOrientation(LinearLayout.VERTICAL);
    transcript.setPadding(12,10,12,20);
    transcriptScroll.addView(transcript);
    root.addView(transcriptScroll,new LinearLayout.LayoutParams(-1,0,1f));

    LinearLayout quick=new LinearLayout(this);
    quick.setOrientation(LinearLayout.HORIZONTAL);
    quick.setPadding(8,6,8,6);
    addQuick(quick,"Status",()->sendMessage("Prüfe den Status"));
    addQuick(quick,"Matrix",()->sendMessage("Starte den Matrix-Test"));
    addQuick(quick,"Forschung",()->sendMessage("Plane einen Hutter-Test"));
    addQuick(quick,"Ordner",this::inspectFolder);
    addQuick(quick,"SafeFlow",()->startActivity(new Intent(this,SafeFlowActivity.class)));
    root.addView(quick);

    LinearLayout footer=new LinearLayout(this);
    footer.setPadding(16,6,16,20);
    footer.setGravity(Gravity.CENTER_VERTICAL);
    editor=new EditText(this);
    editor.setSingleLine(false);
    editor.setMaxLines(3);
    editor.setHint("Schreibe deiner Mama einen Auftrag …");
    editor.setTextSize(16);editor.setTextColor(white);editor.setHintTextColor(muted);
    editor.setBackground(rounded(Color.rgb(22,43,36)));
    editor.setPadding(18,12,18,12);
    editor.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE|
      InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
    footer.addView(editor,new LinearLayout.LayoutParams(0,-2,1f));
    send=new Button(this);send.setText("Senden");send.setAllCaps(false);
    send.setTextColor(Color.BLACK);
    send.setBackgroundTintList(android.content.res.ColorStateList.valueOf(green));
    footer.addView(send,new LinearLayout.LayoutParams(-2,-2));
    send.setOnClickListener(v->sendMessage(editor.getText().toString()));
    root.addView(footer);
    setContentView(root);

    try{
      agent=new OwnerConversationEngine(this);
      JSONArray prior=agent.recent();
      if(prior.length()==0){
        bubble("mama","Rhodium Mama Android ist lokal gestartet. "+
          "Du kannst mir einen Auftrag schreiben. Ich führe nur nachweisbare "+
          "offlinefähige Rhodium-Funktionen aus. Für freie Sprache, "+
          "aktuelle Internetrecherche und vollständige Windows-Mama-Parität "+
          "fehlen noch eigene Komponenten.");
      }else{
        for(int i=0;i<prior.length();i++){
          JSONObject rec=prior.optJSONObject(i);
          if(rec==null||"note".equals(rec.optString("speaker")))continue;
          bubble(rec.optString("speaker"),rec.optString("message"));
        }
      }
    }catch(Exception e){
      bubble("mama","Lokaler Schlüsselspeicher oder Chatverlauf nicht verfügbar: "+
        e.getClass().getSimpleName()+". Keine fremden Daten geladen.");
      send.setEnabled(false);
    }
  }
  private void addQuick(LinearLayout row,String name,Runnable action){
    Button b=new Button(this);b.setText(name);b.setAllCaps(false);b.setTextSize(12);
    LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1f);
    p.setMargins(2,0,2,0);
    row.addView(b,p);b.setOnClickListener(v->action.run());
  }
  @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){
    super.onActivityResult(requestCode,resultCode,data);
    if(requestCode!=PICK_FOLDER||resultCode!=RESULT_OK||data==null)return;
    Uri uri=data.getData();if(uri==null)return;
    try{getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);}
    catch(SecurityException ignored){}
    bubble("owner","Prüfe ausgewählten Android-Ordner nur lesend");
    runBackground(()->{
      String outcome;
      try{outcome=core.scanFolder(uri);}
      catch(Exception e){outcome="BLOCKED: Ordnerprüfung fehlgeschlagen: "+e.getClass().getSimpleName();}
      final String text=outcome;
      runOnUiThread(()->bubble("mama",text));
    });
  }
  @Override protected void onDestroy(){queue.shutdownNow();super.onDestroy();}
}
