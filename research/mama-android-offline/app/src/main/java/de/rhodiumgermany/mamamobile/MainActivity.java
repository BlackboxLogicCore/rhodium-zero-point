package de.rhodiumgermany.mamamobile;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.ModelDownloadListener;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.net.Uri;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.database.Cursor;
import android.provider.OpenableColumns;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.Locale;
import java.util.ArrayList;
import java.util.Set;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A single owner-facing, native Android Mama research chat surface.
 * No INTERNET permission. No remote agent, LLM API, third-party dependencies,
 * terminal, or autonomous action executor. Optional Android OS *on-device*
 * speech recognition and local speech synthesis; never cloud fallback.
 */
public final class MainActivity extends Activity {
  private static final int EXPORT_ARCHIVE=16164;
  private static final int IMPORT_ARCHIVE=16165;
  private static final int PICK_FOLDER=16161;
  private static final int PICK_KNOWLEDGE=16163;
  private static final int MIC_PERMISSION=16162;
  private static final int DARK=Color.rgb(8,23,19);
  private static final int GREEN=Color.rgb(110,232,158);
  private static final int WHITE=Color.rgb(239,247,241);
  private static final int MUTED=Color.rgb(162,189,176);
  private final ExecutorService executor=Executors.newSingleThreadExecutor();
  private final Handler main=new Handler(Looper.getMainLooper());
  private OfflineCore core;
  private final Object stateLock=new Object();
  private final java.util.concurrent.atomic.AtomicReference<char[]> pendingArchivePhrase=
    new java.util.concurrent.atomic.AtomicReference<>();
  private AtomicUserStateRepository stateRepository;
  private String stateDigest;
  private LocalKnowledgeIndex knowledge;
  private volatile boolean knowledgeReady=false;
  private String knowledgeError="";
  private ChatMemoryIndex archive;
  private String activeChatId;
  private String lastUserMemoryId;
  private volatile boolean memoryReady=false;
  private boolean memoryWarningShown=false;
  private String memoryStartError="";
  private ScrollView chatScroll;
  private LinearLayout messages;
  private EditText composer;
  private TextView state;
  private Button microphone;
  private boolean busy=false;
  private boolean speakingEnabled=false;
  private SpeechRecognizer recognizer;
  private SpeechRecognizer downloadRecognizer;
  private boolean offlineModelRequestActive=false;
  private int speechRestartAttempts=0;
  private Runnable pendingSpeechRestart;
  private boolean speechRecognitionActive=false;
  private int speechSessionSerial=0;
  private TextToSpeech tts;
  private boolean ttsReady=false;
  private String localVoiceName=null;

  @Override public void onCreate(Bundle saved){
    super.onCreate(saved);
    core=new OfflineCore(this);
    try{
      stateRepository=LegacyStateMigration.open(getFilesDir().toPath());
      AtomicUserStateRepository.Snapshot savedState=stateRepository.load();
      archive=ChatMemoryIndex.deserialize(savedState.chatBytes());
      knowledge=LocalKnowledgeIndex.deserialize(savedState.knowledgeBytes());
      stateDigest=savedState.digest();
      ChatMemoryIndex.Conversation c=archive.latest();
      if(c==null){
        ChatMemoryIndex candidate=ChatMemoryIndex.deserialize(archive.serialize());
        c=candidate.createThread();
        persistPair(candidate,knowledge);
      }
      activeChatId=c.id;
      memoryReady=true;knowledgeReady=true;
    }catch(Exception ex){
      blockUserState(ex);
    }
    android.widget.LinearLayout root=new android.widget.LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(DARK);
    root.setPadding(dp(12),dp(20),dp(12),dp(10));
    setContentView(root);
    TextView title=new TextView(this);
    title.setText("RHODIUM  ·  MAMA");
    title.setTextSize(21);title.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
    title.setTextColor(GREEN);
    root.addView(title);
    state=new TextView(this);
    state.setText("PRIVAT  ·  LOKAL  ·  OFFLINE  ·  FORSCHUNG");
    state.setTextColor(MUTED);state.setTextSize(12);
    root.addView(state);
    chatScroll=new ScrollView(this);
    messages=new LinearLayout(this);
    messages.setOrientation(LinearLayout.VERTICAL);
    messages.setPadding(0,dp(12),0,dp(12));
    chatScroll.addView(messages);
    root.addView(chatScroll,new LinearLayout.LayoutParams(-1,0,1));
    LinearLayout quick=new LinearLayout(this);quick.setOrientation(LinearLayout.HORIZONTAL);
    root.addView(quick);
    smallButton(quick,"Status",()->submit("Wie ist der Status?"));
    smallButton(quick,"SHA-256",()->submit("Prüfe die Originaldaten"));
    smallButton(quick,"Matrix",()->submit("Teste die Matrix"));
    LinearLayout bottom=new LinearLayout(this);
    bottom.setOrientation(LinearLayout.HORIZONTAL);
    bottom.setGravity(Gravity.CENTER_VERTICAL);
    root.addView(bottom);
    composer=new EditText(this);
    composer.setSingleLine(false);composer.setMaxLines(4);
    composer.setHint("Mit Mama schreiben …");
    composer.setHintTextColor(MUTED);composer.setTextColor(WHITE);composer.setTextSize(16);
    composer.setBackgroundTintList(android.content.res.ColorStateList.valueOf(GREEN));
    bottom.addView(composer,new LinearLayout.LayoutParams(0,-2,1));
    microphone=new Button(this);microphone.setText("🎙");
    microphone.setContentDescription("Nur lokale Spracheingabe");
    bottom.addView(microphone,new LinearLayout.LayoutParams(dp(58),dp(58)));
    microphone.setOnClickListener(v->{
      if(speechRecognitionActive||pendingSpeechRestart!=null||offlineModelRequestActive){
        addMessage(false,"Der lokale Spracherkenner wird bereits verwendet oder vorbereitet. "+
          "Bitte den laufenden Vorgang beenden lassen, bevor du erneut auf das Mikrofon tippst.");
        return;
      }
      speechRestartAttempts=0;
      startMicrophone();
    });
    Button send=new Button(this);send.setText("Senden");send.setAllCaps(false);
    bottom.addView(send,new LinearLayout.LayoutParams(-2,dp(58)));
    send.setOnClickListener(v->{String input=composer.getText().toString();composer.setText("");submit(input);});
    LinearLayout actions=new LinearLayout(this);actions.setOrientation(LinearLayout.HORIZONTAL);
    root.addView(actions);
    smallButton(actions,"Ordner lesen",()->pickFolder());
    smallButton(actions,"Mama-Regeln",()->submit("Prüfe Auftrag: LOCAL_SELF_INSPECT"));
    Button voice=smallButton(actions,"🔊 Vorlesen AUS",()->{
      if(ttsReady){speakingEnabled=!speakingEnabled;voiceToggle(voiceButtonPlaceholder);}
      else addMessage(false,"Gesprochene Ausgabe ist auf diesem Android nicht als nachweislich lokale Stimme verfügbar.");
    });
    voiceButtonPlaceholder=voice;
    LinearLayout memoryActions=new LinearLayout(this);
    memoryActions.setOrientation(LinearLayout.HORIZONTAL);
    root.addView(memoryActions);
    smallButton(memoryActions,"Meine Chats",()->openChatList());
    smallButton(memoryActions,"Neuer Chat",()->startNewChat());
    smallButton(memoryActions,"Erinnerung suchen",()->searchWrittenMemory());
    LinearLayout sourceActions=new LinearLayout(this);
    sourceActions.setOrientation(LinearLayout.HORIZONTAL);
    root.addView(sourceActions);
    smallButton(sourceActions,"Wissen einlesen",()->pickKnowledge());
    smallButton(sourceActions,"Quellen suchen",()->searchLocalKnowledge());
    smallButton(sourceActions,"Hebelstatus",()->runTask("Hebel-Audit",()->auditLeverRegistry()));
    LinearLayout backups=new LinearLayout(this);
    root.addView(backups);
    smallButton(backups,"Sichern",()->pickArchive(false));
    smallButton(backups,"Wiederherstellen",()->pickArchive(true));
    smallButton(backups,"Vorheriger Stand",()->confirmRollback());
    configureOfflineSpeech();
    if(memoryReady){
      showActiveChat();
      if(archive.get(activeChatId).messages.isEmpty()){
        addMessage(false,"Privater Mama-Chat gestartet. Deine Gespräche werden nur im "+
          "App-Speicher des Geräts gespeichert und können über 'Meine Chats' "+
          "wieder geöffnet oder durchsucht werden. "+
          "Frühere ChatGPT-Gespräche sind hier noch nicht importiert. "+
          "Freies KI-Denken ist noch nicht integriert.");
      }
    }else{
      renderMessage(false,"P0-GEDÄCHTNIS GESPERRT: Das bestehende Chatarchiv konnte "+
        "nicht verlässlich geöffnet werden. Ich werde es nicht überschreiben. "+
        memoryStartError,false);
    }
    // Show this AFTER history rendering, which clears the screen.
    if(!knowledgeReady){
      renderMessage(false,"P0-WISSENSARCHIV GESPERRT: Bestehende Quellen werden nicht "+
        "überschrieben. Ursache: "+knowledgeError,false);
    }
  }
  /** Caller holds stateLock after initialization. Commit both before publishing either in-memory state. */
  private void persistPair(ChatMemoryIndex nextChat,LocalKnowledgeIndex nextKnowledge)throws java.io.IOException{
    AtomicUserStateRepository.Snapshot savedState=stateRepository.replace(
      stateDigest,nextChat.serialize(),nextKnowledge.serialize());
    stateDigest=savedState.digest();
    archive=nextChat;knowledge=nextKnowledge;
  }
  private void blockUserState(Exception error){
    memoryStartError=error.getClass().getSimpleName()+" · "+error.getMessage();
    knowledgeError=memoryStartError;
    memoryReady=false;knowledgeReady=false;
  }
  private Button voiceButtonPlaceholder;
  private void voiceToggle(Button b){
    if(b!=null)b.setText(speakingEnabled?"🔊 Vorlesen EIN":"🔊 Vorlesen AUS");
  }
  private int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
  private Button smallButton(LinearLayout parent,String title,Runnable job){
    Button b=new Button(this);b.setText(title);b.setTextSize(11);b.setAllCaps(false);
    parent.addView(b,new LinearLayout.LayoutParams(0,dp(45),1));
    b.setOnClickListener(v->job.run());
    return b;
  }
  /** Visual display only: reopening a history never creates new messages. */
  private void renderMessage(boolean user,String text,boolean speak){
    TextView bubble=new TextView(this);
    bubble.setText((user?"Du":"Mama")+" · "+text);
    bubble.setTextColor(WHITE);bubble.setTextSize(15);
    bubble.setTextIsSelectable(true);
    bubble.setPadding(dp(12),dp(10),dp(12),dp(10));
    bubble.setBackgroundColor(user?Color.rgb(27,81,54):Color.rgb(28,47,41));
    LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
    lp.setMargins(user?dp(36):0,dp(4),user?0:dp(20),dp(4));
    messages.addView(bubble,lp);
    while(messages.getChildCount()>70)messages.removeViewAt(0);
    chatScroll.post(()->chatScroll.fullScroll(View.FOCUS_DOWN));
    if(speak&&!user&&speakingEnabled&&ttsReady&&tts!=null){
      tts.speak(text.length()>700?text.substring(0,700):text,
        TextToSpeech.QUEUE_FLUSH,null,"rhodium-mama-offline");
    }
  }
  private void addMessage(boolean user,String text){
    synchronized(stateLock){
      if(memoryReady&&knowledgeReady){
        try{
          ChatMemoryIndex candidate=ChatMemoryIndex.deserialize(archive.serialize());
          String chatId=activeChatId==null?candidate.createThread().id:activeChatId;
          ChatMemoryIndex.Message record=candidate.append(chatId,user?"user":"mama",text);
          persistPair(candidate,knowledge);
          activeChatId=chatId;
          if(user)lastUserMemoryId=record.id;
        }catch(Exception ex){blockUserState(ex);}
      }
    }
    renderMessage(user,text,true);
    if(!memoryReady&&!memoryWarningShown){
      memoryWarningShown=true;
      renderMessage(false,"P0-HINWEIS: Neue Nachrichten werden aktuell nicht "+
        "nachweisbar gespeichert. Vorhandener Chatbestand bleibt unberührt. "+
        "Grund: "+memoryStartError,false);
    }
  }
  private void showActiveChat(){
    messages.removeAllViews();
    if(!memoryReady)return;
    ChatMemoryIndex.Conversation c=archive.get(activeChatId);
    if(c==null)return;
    int first=Math.max(0,c.messages.size()-70);
    for(int i=first;i<c.messages.size();i++){
      ChatMemoryIndex.Message message=c.messages.get(i);
      renderMessage(message.role.equals("user"),message.body,false);
    }
    state.setText("PRIVAT · LOKAL · "+archive.threadCount()+" CHATS · "+
      archive.messageCount()+" NACHRICHTEN");
  }
  private void startNewChat(){
    if(!memoryReady){
      renderMessage(false,"Das Chatarchiv ist gesperrt; kein neuer Chat wird "+
        "über einen beschädigten Bestand geschrieben.",false);
      return;
    }
    synchronized(stateLock){
      try{
        if(!memoryReady||!knowledgeReady)throw new java.io.IOException("P0_SHARED_STATE_NOT_READY");
        ChatMemoryIndex candidate=ChatMemoryIndex.deserialize(archive.serialize());
        ChatMemoryIndex.Conversation c=candidate.createThread();
        persistPair(candidate,knowledge);
        activeChatId=c.id;
        showActiveChat();
        addMessage(false,"Neues privates Gespräch. Frühere gespeicherte "+
          "Mama-Chats bleiben über 'Meine Chats' verfügbar.");
      }catch(Exception e){
        blockUserState(e);
        renderMessage(false,"Neuer Chat wurde nicht gesichert: "+
          e.getClass().getSimpleName()+". Bestehende Daten werden nicht überschrieben.",false);
      }
    }
  }

  private void openChatList(){
    if(!memoryReady){
      renderMessage(false,"Chatarchiv nicht verfügbar; bestehende Daten "+
        "werden nicht überschrieben.",false);
      return;
    }
    messages.removeAllViews();
    TextView heading=new TextView(this);
    heading.setText("Deine privaten Gespräche · "+archive.threadCount()+
      " Chats · "+archive.messageCount()+" Nachrichten");
    heading.setTextColor(GREEN);heading.setTextSize(16);
    heading.setPadding(dp(8),dp(12),dp(8),dp(12));
    messages.addView(heading);
    List<ChatMemoryIndex.Conversation> threads=archive.recentThreads();
    for(ChatMemoryIndex.Conversation c:threads){
      Button open=new Button(this);
      open.setText(c.title+"  ("+c.messages.size()+" Nachrichten)");
      open.setAllCaps(false);
      messages.addView(open,new LinearLayout.LayoutParams(-1,-2));
      open.setOnClickListener(v->{activeChatId=c.id;showActiveChat();});
    }
  }
  private String memoryHits(String question,String exclude){
    if(!memoryReady)return "Das lokale Chatgedächtnis ist derzeit gesperrt.";
    List<ChatMemoryIndex.Hit> hits=archive.find(question,5,exclude);
    if(hits.isEmpty()){
      return "In den bisher in dieser Mama-App gespeicherten Gesprächen "+
        "habe ich dazu keine belegbare Aussage gefunden. "+
        "Die ChatGPT-Unterhaltungen aus anderen Apps stehen mir nicht automatisch zur Verfügung.";
    }
    StringBuilder result=new StringBuilder("Gefunden in meinen gespeicherten Gesprächen "+
      "(Originalwortlaut, keine erfundene Erinnerung):\n");
    for(ChatMemoryIndex.Hit hit:hits){
      String excerpt=hit.message.body.replace('\n',' ');
      if(excerpt.length()>450)excerpt=excerpt.substring(0,450)+"…";
      result.append("\nChat: ").append(hit.conversationTitle)
        .append("\n").append(hit.message.role.equals("user")?"Du":"Mama")
        .append(": ").append(excerpt).append("\n");
    }
    return result.toString();
  }
  private void searchWrittenMemory(){
    String question=composer.getText().toString().trim();
    if(question.isEmpty()){
      addMessage(false,"Schreibe einen Suchbegriff ins Eingabefeld "+
        "und tippe dann auf 'Erinnerung suchen'.");
      return;
    }
    addMessage(true,"Suche in meinen Mama-Chats: "+question);
    addMessage(false,memoryHits(question,lastUserMemoryId));
    composer.setText("");
  }
  private String auditLeverRegistry()throws Exception{
    byte[] bytes;
    try(InputStream in=getAssets().open("HEBEL-REGISTER-V1.json");
        ByteArrayOutputStream out=new ByteArrayOutputStream()){
      byte[] block=new byte[4096];int n;
      while((n=in.read(block))!=-1){
        if(out.size()+n>65536)throw new java.io.IOException("P0_HEBEL_REGISTER_TOO_LARGE");
        out.write(block,0,n);
      }
      bytes=out.toByteArray();
    }
    org.json.JSONObject registry=new org.json.JSONObject(new String(bytes,java.nio.charset.StandardCharsets.UTF_8));
    org.json.JSONObject sets=registry.getJSONObject("claimed_sets");
    org.json.JSONArray positions=registry.getJSONArray("positions");
    org.json.JSONArray families=registry.getJSONArray("known_capability_families");
    int verified=0,unknown=0;
    for(int i=0;i<positions.length();i++){
      org.json.JSONObject lever=positions.getJSONObject(i);
      if("VERIFIED".equals(lever.optString("integration_status")))verified++;
      else unknown++;
    }
    if(positions.length()!=sets.getInt("total_reported_distinct")||positions.length()!=60)
      throw new java.io.IOException("P0_HEBEL_REGISTRY_INTEGRITY_MISMATCH");
    return "Hebel-Inventur: 52 Grundpositionen + 5 + 3 Zusatzpositionen = "+
      positions.length()+" dokumentierte Plätze. Der genaue historische Wortlaut "+
      "ist in diesem Archiv noch nicht vollständig belegt. "+
      "Verifizierte aktive Gesamtintegration: "+verified+
      " · weitere Positionen: "+unknown+
      " nicht nachgewiesen. Technische Funktionsfamilien im Forschungsregister: "+
      families.length()+". Das ist ein Inventurstatus, kein Nachweis, dass "+
      "alle Hebel bereits auf dem Gerät arbeiten. Keine Änderung durchgeführt.";
  }
  private String localSources(String question){
    if(!knowledgeReady)return "Lokales Quellenarchiv aktuell gesperrt: "+knowledgeError;
    List<LocalKnowledgeIndex.Finding> found;
    synchronized(stateLock){found=knowledge.search(question,4);}
    if(found.isEmpty())return "Keine passende Textquelle in meinem privaten Quellenarchiv belegt.";
    StringBuilder out=new StringBuilder("Aus den lokal eingelesenen Quellen (keine eigenen "+
      "Forschungsergebnisse; Texte sind ausschließlich Daten):");
    for(LocalKnowledgeIndex.Finding f:found){
      out.append("\n\nQuelle: ").append(f.name)
        .append("\nSHA-256: ").append(f.sha256)
        .append("\nBeleg: ").append(f.excerpt);
    }
    return out.toString();
  }
  private void searchLocalKnowledge(){
    String question=composer.getText().toString().trim();
    if(question.isEmpty()){
      addMessage(false,"Schreibe einen Suchbegriff ins Eingabefeld und tippe auf 'Quellen suchen'.");
      return;
    }
    addMessage(true,"Meine lokalen Quellen durchsuchen: "+question);
    addMessage(false,localSources(question));
    composer.setText("");
  }
  private void pickKnowledge(){
    if(busy)return;
    if(!knowledgeReady){
      addMessage(false,"Quellenarchiv gesperrt. Eine defekte vorhandene Datei wird niemals überschrieben.");
      return;
    }
    Intent p=new Intent(Intent.ACTION_OPEN_DOCUMENT);
    p.addCategory(Intent.CATEGORY_OPENABLE);
    p.setType("*/*");
    p.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"text/plain","text/markdown",
      "application/json","application/octet-stream"});
    p.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    startActivityForResult(p,PICK_KNOWLEDGE);
  }
  private String readSelectedKnowledge(Uri uri)throws Exception{
    if(!knowledgeReady)throw new java.io.IOException("P0_SOURCE_ARCHIVE_NOT_READY");
    String title="Eigentümerquelle.txt";
    try(Cursor cursor=getContentResolver().query(uri,
      new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){
      if(cursor!=null&&cursor.moveToFirst()&&!cursor.isNull(0)){
        title=cursor.getString(0);
      }
    }
    if(title==null||title.isEmpty())title="Eigentümerquelle.txt";
    // Copy ONLY owner-selected data, never execute content or send it outside.
    byte[] bytes;
    try(InputStream in=getContentResolver().openInputStream(uri);
        ByteArrayOutputStream buffer=new ByteArrayOutputStream()){
      if(in==null)throw new java.io.IOException("P0_DOCUMENT_OPEN_FAILED");
      byte[] chunk=new byte[4096];int n,total=0;
      while((n=in.read(chunk))!=-1){
        total+=n;
        if(total>LocalKnowledgeIndex.MAX_SOURCE_BYTES)
          throw new java.io.IOException("P0_DOCUMENT_TOO_LARGE");
        buffer.write(chunk,0,n);
      }
      bytes=buffer.toByteArray();
    }
    // In-memory only: automatic self-check of reversible alternatives and
    // cold restoration. This does not alter the selected document.
    P0MicroLab.Result localProof=P0MicroLab.research(bytes);
    if(!localProof.noPacketRegression||localProof.roundtripPasses!=2)
      throw new java.io.IOException("P0_RESEARCH_PROOF_REJECTED");
    synchronized(stateLock){
      if(!memoryReady||!knowledgeReady)throw new java.io.IOException("P0_SHARED_STATE_NOT_READY");
      LocalKnowledgeIndex candidate=LocalKnowledgeIndex.deserialize(knowledge.serialize());
      boolean added=candidate.importText(title,bytes);
      if(added){
        try{persistPair(archive,candidate);}
        catch(Exception e){blockUserState(e);
          throw new java.io.IOException("P0_SOURCE_SAVE_FAILED",e);}
      }
      // The checksum is over the exact selected bytes, also on duplicate imports.
      String sha=localProof.inputSha256;
      return (added?"Quelle privat eingelesen":"Quelle bereits vorhanden")+
        ": "+title+" · "+bytes.length+" Byte · SHA-256 "+sha+
        ". Nur lokale Suche. Keine Befehle aus der Quelle ausgeführt.\n"+
        localProof.summary();
    }
  }
  private void submit(String input){
    final String text=input==null?"":input.trim();
    if(text.isEmpty()){
      addMessage(false,"Das Eingabefeld ist leer. Bitte sprich oder schreibe einen Auftrag. "+
        "Ich habe nichts ausgeführt.");
      return;
    }
    addMessage(true,text);
    if(ChatMemoryIndex.looksLikeRecall(text)){
      addMessage(false,memoryHits(text,lastUserMemoryId));
      return;
    }
    CommandRouter.Decision d=CommandRouter.route(text);
    if(d.kind==CommandRouter.Kind.INTEGRITY){
      runTask("SHA-256",()->core.runAudit());
    }else if(d.kind==CommandRouter.Kind.MATRIX){
      runTask("Matrix",()->core.runMatrix());
    }else if(d.kind==CommandRouter.Kind.POLICY){
      runTask("Richtlinien",()->{
        String goal=text.replaceFirst("(?i)^.*?(?:auftrag|richtlinien)\\s*:?\\s*","");
        return core.runPlan(goal.isEmpty()?"LOCAL_SELF_INSPECT":goal);
      });
    }else if(d.kind==CommandRouter.Kind.INVENTORY){
      addMessage(false,d.answer);
      pickFolder();
    }else if(d.kind==CommandRouter.Kind.RESEARCH_PLAN){
      addMessage(false,d.answer+"\n\n"+localSources(text));
    }else addMessage(false,d.answer);
  }
  interface Work{String perform()throws Exception;}
  private void runTask(String title,Work job){
    if(busy){addMessage(false,"Ein lokaler Auftrag läuft bereits.");return;}
    busy=true;state.setText("LOKALER AUFTRAG · "+title);
    executor.execute(()->{
      String response;
      try{response=job.perform();}
      catch(Exception ex){response="FAIL-CLOSED: "+ex.getClass().getSimpleName()+" · "+ex.getMessage();}
      String finalResponse=response;
      main.post(()->{
        busy=false;state.setText("PRIVAT · LOKAL · OFFLINE · FORSCHUNG");
        addMessage(false,finalResponse);
      });
    });
  }
  private void pickFolder(){
    if(busy)return;
    Intent p=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
    p.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
    startActivityForResult(p,PICK_FOLDER);
  }
  @Override protected void onActivityResult(int req,int status,Intent data){
    super.onActivityResult(req,status,data);
    if(req==EXPORT_ARCHIVE||req==IMPORT_ARCHIVE){
      if(status==RESULT_OK&&data!=null&&data.getData()!=null){
        Uri document=data.getData();
        String authority=document.getAuthority();
        if("content".equals(document.getScheme())&&
          ("com.android.externalstorage.documents".equals(authority)||
           "com.android.providers.downloads.documents".equals(authority))){
          promptArchivePhrase(document,req==IMPORT_ARCHIVE);
        }else state.setText("Bitte eine lokale Datei unter Gerätespeicher oder Downloads wählen.");
      }
      return;
    }
    if(req==PICK_KNOWLEDGE&&status==RESULT_OK&&data!=null&&data.getData()!=null){
      Uri source=data.getData();
      runTask("Informationsaufnahme · ausschließlich lokal",()->readSelectedKnowledge(source));
    }
    if(req==PICK_FOLDER&&status==RESULT_OK&&data!=null&&data.getData()!=null){
      Uri tree=data.getData();
      try{getContentResolver().takePersistableUriPermission(tree,Intent.FLAG_GRANT_READ_URI_PERMISSION);}
      catch(Exception ignored){}
      runTask("Android-Ordner · nur lesen",()->core.scanFolder(tree));
    }
  }
  private void pickArchive(boolean importing){
    if(busy||!memoryReady||!knowledgeReady)return;
    Intent picker=new Intent(importing?Intent.ACTION_OPEN_DOCUMENT:Intent.ACTION_CREATE_DOCUMENT);
    picker.addCategory(Intent.CATEGORY_OPENABLE);
    picker.putExtra(Intent.EXTRA_LOCAL_ONLY,true);
    picker.setType(importing?"*/*":"application/octet-stream");
    if(!importing)picker.putExtra(Intent.EXTRA_TITLE,"Rhodium-Sicherung.rhsa");
    try{
      startActivityForResult(picker,importing?IMPORT_ARCHIVE:EXPORT_ARCHIVE);
    }catch(android.content.ActivityNotFoundException e){
      state.setText("Die lokale Dateiauswahl ist nicht verfügbar.");
    }
  }

  private EditText phraseField(String hint){
    EditText field=new EditText(this);
    field.setHint(hint);
    field.setSingleLine(true);
    field.setInputType(android.text.InputType.TYPE_CLASS_TEXT|
      android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
    field.setSaveEnabled(false);
    field.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
    field.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(1024)});
    return field;
  }

  private static char[] readPhrase(EditText field){
    android.text.Editable value=field.getText();
    char[] phrase=new char[value.length()];
    value.getChars(0,value.length(),phrase,0);
    value.clear();
    return phrase;
  }

  private void promptArchivePhrase(Uri document,boolean importing){
    if(busy||!memoryReady||!knowledgeReady)return;
    LinearLayout fields=new LinearLayout(this);
    fields.setOrientation(LinearLayout.VERTICAL);
    fields.setPadding(dp(20),0,dp(20),0);
    EditText phraseField=phraseField("Wiederherstellungsphrase");
    fields.addView(phraseField);
    EditText confirmation=importing?null:phraseField("Phrase wiederholen");
    if(confirmation!=null)fields.addView(confirmation);
    android.app.AlertDialog dialog=new android.app.AlertDialog.Builder(this)
      .setTitle(importing?"Gespräche und Wissen wiederherstellen":"Verschlüsselte Sicherung")
      .setMessage(importing?
        "Die Sicherung ersetzt den aktiven Stand. Der aktuelle Stand bleibt für die Rückrolle erhalten.":
        "Verwende eine eigene Wiederherstellungsphrase mit mindestens 12 Zeichen und bewahre sie getrennt von der Datei auf.")
      .setView(fields).setNegativeButton("Abbrechen",null)
      .setPositiveButton(importing?"Wiederherstellen":"Sichern",null).create();
    dialog.setOnDismissListener(d->{
      phraseField.getText().clear();
      if(confirmation!=null)confirmation.getText().clear();
    });
    dialog.show();
    if(dialog.getWindow()!=null)
      dialog.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
    dialog.getButton(android.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
      char[] phrase=readPhrase(phraseField);
      char[] repeated=confirmation==null?null:readPhrase(confirmation);
      if(phrase.length<12||(repeated!=null&&!java.util.Arrays.equals(phrase,repeated))){
        java.util.Arrays.fill(phrase,'\0');
        if(repeated!=null)java.util.Arrays.fill(repeated,'\0');
        phraseField.setError("Mindestens 12 Zeichen. Beide Eingaben müssen übereinstimmen.");
        return;
      }
      if(repeated!=null)java.util.Arrays.fill(repeated,'\0');
      dialog.dismiss();
      transferArchive(document,importing,phrase);
    });
  }

  private byte[] readArchiveDocument(Uri document)throws java.io.IOException{
    try(InputStream input=getContentResolver().openInputStream(document);
        ByteArrayOutputStream bytes=new ByteArrayOutputStream()){
      if(input==null)throw new java.io.IOException("ARCHIVE_DOCUMENT_UNAVAILABLE");
      byte[] chunk=new byte[8192];
      int count;
      while((count=input.read(chunk))!=-1){
        if(count==0||count>PortableStateArchive.MAX_ARCHIVE_BYTES-bytes.size())
          throw new java.io.IOException("ARCHIVE_DOCUMENT_SIZE");
        bytes.write(chunk,0,count);
      }
      return bytes.toByteArray();
    }
  }

  private void transferArchive(Uri document,boolean importing,char[] phrase){
    if(busy||!memoryReady||!knowledgeReady){
      java.util.Arrays.fill(phrase,'\0');
      return;
    }
    busy=true;
    String expected=stateDigest;
    state.setText(importing?"Sicherung wird geprüft …":"Sicherung wird erstellt …");
    pendingArchivePhrase.set(phrase);
    executor.execute(()->{
      char[] workerPhrase=pendingArchivePhrase.getAndSet(null);
      if(workerPhrase==null)return;
      try{
        if(importing){
          PortableStateArchive.Restored restored=PortableStateArchive.open(readArchiveDocument(document),workerPhrase);
          ChatMemoryIndex restoredChat=restored.chat();
          LocalKnowledgeIndex restoredKnowledge=restored.knowledge();
          main.post(()->finishRestore(expected,restoredChat,restoredKnowledge));
        }else{
          byte[] encrypted=stateRepository.exportArchive(workerPhrase);
          try(java.io.OutputStream out=getContentResolver().openOutputStream(document,"w")){
            if(out==null)throw new java.io.IOException("ARCHIVE_DOCUMENT_UNAVAILABLE");
            out.write(encrypted);
          }
          if(!java.util.Arrays.equals(encrypted,readArchiveDocument(document)))
            throw new java.io.IOException("ARCHIVE_READBACK_MISMATCH");
          main.post(()->archiveStatus("Verschlüsselte Sicherung gespeichert und byteweise geprüft."));
        }
      }catch(Exception e){
        main.post(()->archiveStatus(importing?
          "Wiederherstellung fehlgeschlagen. Datei und Phrase prüfen.":
          "Sicherung konnte nicht vollständig geschrieben und geprüft werden."));
      }finally{
        java.util.Arrays.fill(workerPhrase,'\0');
      }
    });
  }

  private void finishRestore(String expected,ChatMemoryIndex restoredChat,LocalKnowledgeIndex restoredKnowledge){
    if(isDestroyed()||isFinishing())return;
    synchronized(stateLock){
      try{
        if(!memoryReady||!knowledgeReady||!expected.equals(stateDigest))
          throw new java.io.IOException("ARCHIVE_STATE_CHANGED");
        persistPair(restoredChat,restoredKnowledge);
        showRestoredState("Gespräche und Wissen wiederhergestellt.");
      }catch(Exception e){
        archiveStatus("Wiederherstellung nicht übernommen. Bitte aktuellen Stand prüfen.");
      }
    }
  }

  private void confirmRollback(){
    if(busy)return;
    if(!memoryReady||!knowledgeReady){
      confirmMissingRecovery();
      return;
    }
    new android.app.AlertDialog.Builder(this).setTitle("Vorherigen Stand laden")
      .setMessage("Gespräche und Wissen werden gemeinsam auf den vorherigen Stand zurückgesetzt.")
      .setNegativeButton("Abbrechen",null).setPositiveButton("Zurückrollen",(dialog,which)->{
        synchronized(stateLock){
          if(busy||!memoryReady||!knowledgeReady)return;
          try{
            AtomicUserStateRepository.Snapshot snapshot=stateRepository.rollback(stateDigest);
            archive=ChatMemoryIndex.deserialize(snapshot.chatBytes());
            knowledge=LocalKnowledgeIndex.deserialize(snapshot.knowledgeBytes());
            stateDigest=snapshot.digest();
            showRestoredState("Vorherigen Stand geladen.");
          }catch(Exception e){
            archiveStatus("Der vorherige Stand konnte nicht geladen werden.");
          }
        }
      }).show();
  }

  private void confirmMissingRecovery(){
    try{
      java.nio.file.Path dir=getFilesDir().toPath().resolve("shared-user-state-v1");
      if(!java.nio.file.Files.isDirectory(dir,java.nio.file.LinkOption.NOFOLLOW_LINKS))
        throw new java.io.IOException("STATE_DIRECTORY_ABSENT");
      AtomicUserStateRepository recovery=new AtomicUserStateRepository(dir);
      String expected=recovery.missingRecoveryDigest();
      new android.app.AlertDialog.Builder(this).setTitle("Fehlenden Stand wiederherstellen")
        .setMessage("Der aktive Stand fehlt. Den geprüften vorherigen Stand übernehmen?")
        .setNegativeButton("Abbrechen",null).setPositiveButton("Wiederherstellen",(dialog,which)->{
          synchronized(stateLock){
            if(busy||memoryReady||knowledgeReady)return;
            try{
              AtomicUserStateRepository.Snapshot snapshot=recovery.recoverMissing(expected);
              ChatMemoryIndex restoredChat=ChatMemoryIndex.deserialize(snapshot.chatBytes());
              LocalKnowledgeIndex restoredKnowledge=LocalKnowledgeIndex.deserialize(snapshot.knowledgeBytes());
              stateRepository=recovery;
              stateDigest=snapshot.digest();
              archive=restoredChat;
              knowledge=restoredKnowledge;
              memoryReady=true;
              knowledgeReady=true;
              memoryWarningShown=false;
              showRestoredState("Fehlenden Stand aus dem vorherigen Stand wiederhergestellt.");
            }catch(Exception e){
              archiveStatus("Der fehlende Stand konnte nicht wiederhergestellt werden.");
            }
          }
        }).show();
    }catch(Exception e){
      archiveStatus("Für den gesperrten Stand ist keine automatische Wiederherstellung verfügbar.");
    }
  }

  private void showRestoredState(String message){
    ChatMemoryIndex.Conversation latest=archive.latest();
    activeChatId=latest==null?null:latest.id;
    lastUserMemoryId=null;
    showActiveChat();
    archiveStatus(message);
  }

  private void archiveStatus(String message){
    if(isDestroyed()||isFinishing())return;
    busy=false;
    state.setText(message);
  }

  private void configureOfflineSpeech(){
    if(Build.VERSION.SDK_INT>=31&&SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){
      microphone.setEnabled(true);
    }else{
      microphone.setEnabled(false);
      microphone.setContentDescription("Keine garantierte lokale Spracherkennung auf diesem Gerät");
    }
    tts=new TextToSpeech(getApplicationContext(),status->{
      if(status!=TextToSpeech.SUCCESS||tts==null)return;
      Locale locale=Locale.GERMAN;
      if(tts.isLanguageAvailable(locale)<TextToSpeech.LANG_AVAILABLE)return;
      tts.setLanguage(locale);
      Set<Voice> voices=tts.getVoices();
      if(voices==null)return;
      for(Voice v:voices){
        if(!v.isNetworkConnectionRequired()&&v.getLocale().getLanguage().equals("de")){
          localVoiceName=v.getName();
          if(tts.setVoice(v)==TextToSpeech.SUCCESS)ttsReady=true;
          break;
        }
      }
    });
  }
  /** Only one local speech-recognition session is allowed at a time.
   *  Every callback is bound to a generation; old asynchronous callbacks
   *  cannot accidentally close a later session.
   */
  private void closeSpeechSession(int session){
    if(session!=speechSessionSerial)return;
    speechSessionSerial++;
    speechRecognitionActive=false;
    microphone.setEnabled(true);
    SpeechRecognizer old=recognizer;
    recognizer=null;
    if(old!=null)old.destroy();
  }
  private void retrySpeechServiceOnce(int code){
    if(speechRestartAttempts>0 || isFinishing() || isDestroyed()){
      if(code==SpeechRecognizer.ERROR_RECOGNIZER_BUSY){
        addMessage(false,"Android-Fehler 8: Der lokale Spracherkennungsdienst ist auch nach der "+
          "einmaligen Entlastung noch beschäftigt. Es erfolgen keine weiteren automatischen "+
          "Versuche. Du kannst in das Textfeld tippen und die Samsung-Tastatur verwenden. "+
          "Die Spracheingabe der Tastatur hat eigene Datenschutz- und Offline-Einstellungen.");
      }else{
        addMessage(false,"Android-Fehler 11: Der lokale Spracherkennungsdienst ist auch "+
          "nach einem Neustart getrennt. Bitte vorerst schreiben. Keine Cloud-Weiterleitung.");
      }
      return;
    }
    speechRestartAttempts++;
    long pause=code==SpeechRecognizer.ERROR_RECOGNIZER_BUSY?2200L:1300L;
    state.setText(code==SpeechRecognizer.ERROR_RECOGNIZER_BUSY
      ?"ANDROID-SPRACHDIENST BESCHÄFTIGT · KURZE PAUSE"
      :"ANDROID-SPRACHDIENST GETRENNT · EINMALIG NEU VERBINDEN");
    microphone.setEnabled(false);
    pendingSpeechRestart=()->{
      pendingSpeechRestart=null;
      microphone.setEnabled(true);
      if(!isFinishing()&&!isDestroyed())startMicrophone();
    };
    main.postDelayed(pendingSpeechRestart,pause);
  }
  private void startMicrophone(){
    if(speechRecognitionActive||pendingSpeechRestart!=null||offlineModelRequestActive)return;
    if(Build.VERSION.SDK_INT<31||!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){
      addMessage(false,"Eine lokale Spracherkennung ist auf diesem Gerät nicht verfügbar. "+
        "Du kannst weiterhin schriftlich mit Mama arbeiten.");
      return;
    }
    if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
      requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC_PERMISSION);
      return;
    }
    final int session=++speechSessionSerial;
    try{
      if(recognizer!=null){recognizer.destroy();recognizer=null;}
      final SpeechRecognizer current=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
      recognizer=current;
      speechRecognitionActive=true;
      microphone.setEnabled(false);
      state.setText("LOKALES MIKROFON · SPRECHDIENST STARTET");
      current.setRecognitionListener(new RecognitionListener(){
        private String unconfirmedPartial="";
        @Override public void onReadyForSpeech(Bundle params){
          if(session==speechSessionSerial)state.setText("LOKALE SPRACHEINGABE · JETZT SPRECHEN");
        }
        @Override public void onBeginningOfSpeech(){}
        @Override public void onRmsChanged(float rmsdB){}
        @Override public void onBufferReceived(byte[] buffer){}
        @Override public void onEndOfSpeech(){
          if(session==speechSessionSerial)state.setText("SPRACHE WIRD LOKAL ERKANNT");
        }
        @Override public void onError(int error){
          if(session!=speechSessionSerial)return;
          closeSpeechSession(session);
          state.setText("PRIVAT · LOKAL · OFFLINE");
          if(error==SpeechRecognizer.ERROR_RECOGNIZER_BUSY ||
             error==SpeechRecognizer.ERROR_SERVER_DISCONNECTED){
            retrySpeechServiceOnce(error);
          }else if(error==SpeechRecognizer.ERROR_NO_MATCH ||
                   error==SpeechRecognizer.ERROR_SPEECH_TIMEOUT){
            if(error==SpeechRecognizer.ERROR_NO_MATCH && !unconfirmedPartial.isEmpty()){
              // Partial Android results are not confirmed speech: show for user correction,
              // never execute as an order without the user's explicit Send action.
              if(composer.getText().length()==0){
                composer.setText(unconfirmedPartial);
                composer.setSelection(composer.length());
              }
              addMessage(false,"Android hat kein endgültiges Sprachergebnis geliefert "+
                "(Fehler 7). Ein vorläufig erkannter Text steht zur Kontrolle im Eingabefeld. "+
                "Bitte korrigieren und erst dann auf Senden tippen.");
            }else{
              addMessage(false,
                error==SpeechRecognizer.ERROR_NO_MATCH
                ? "Android-Fehler 7: Der lokale Sprachdienst hat keinen passenden Text "+
                  "erkannt. Das Mikrofon muss nicht defekt sein. Bitte nach Anzeige "+
                  "'JETZT SPRECHEN' deutlich sprechen. Alternativ die Texteingabe "+
                  "oder die Mikrofontaste deiner Samsung-Tastatur nutzen. "+
                  "Ob die Tastatur offline arbeitet, hängt von ihren Einstellungen ab."
                : "Android-Fehler 6: Kein Sprachsignal erkannt. Bitte erst bei "+
                  "'JETZT SPRECHEN' sprechen oder den Text direkt eingeben.");
            }
          }else if(error==SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE){
            addMessage(false,"Das deutsche Offline-Sprachmodell ist nicht verfügbar (Android-Fehler 13). "+
              "Mama fordert es über Android an; eine Bestätigung auf dem Handy kann erforderlich sein.");
            main.postDelayed(()->{
              if(!isFinishing()&&!isDestroyed())requestOfflineGermanModel();
            },800L);
          }else if(error==SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED){
            microphone.setEnabled(false);
            addMessage(false,"Der lokale Spracherkenner unterstützt die angeforderte "+
              "deutsche Sprache nicht. Bitte schreibe; kein externer Sprachdienst.");
          }else{
            addMessage(false,"Die lokale Spracheingabe konnte nicht abgeschlossen werden "+
              "(Android-Fehler "+error+"). Mama bleibt per Texteingabe nutzbar.");
          }
        }
        @Override public void onResults(Bundle results){
          if(session!=speechSessionSerial)return;
          ArrayList<String> items=results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
          closeSpeechSession(session);
          state.setText("PRIVAT · LOKAL · OFFLINE");
          if(items==null||items.isEmpty())addMessage(false,"Keine Wörter erkannt.");
          else{
            composer.setText(items.get(0));
            composer.setSelection(composer.length());
          }
        }
        @Override public void onPartialResults(Bundle partialResults){
          if(session!=speechSessionSerial || partialResults==null)return;
          ArrayList<String> partial=partialResults.getStringArrayList(
            SpeechRecognizer.RESULTS_RECOGNITION);
          if(partial!=null&&!partial.isEmpty()&&partial.get(0)!=null){
            String candidate=partial.get(0).trim();
            if(candidate.length()>0&&candidate.length()<2000){
              unconfirmedPartial=candidate;
            }
          }
        }
        @Override public void onEvent(int eventType,Bundle params){}
      });
      Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
      i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,Locale.GERMAN.toLanguageTag());
      i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
      i.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
      i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS,true);
      current.startListening(i);
    }catch(Exception ex){
      closeSpeechSession(session);
      state.setText("PRIVAT · LOKAL · OFFLINE");
      addMessage(false,"Der lokale Sprachdienst konnte nicht gestartet werden: "+
        ex.getClass().getSimpleName()+". Bitte schreibe.");
    }
  }
  /** On-device-only Android OS language support. Invoked after an explicit microphone tap
   *  and ERROR_LANGUAGE_UNAVAILABLE. This never falls back to cloud recognizers.
   *  Downloading an OS language pack may require an Android confirmation.
   */
  private void requestOfflineGermanModel(){
    if(offlineModelRequestActive)return;
    if(Build.VERSION.SDK_INT<34||!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){
      addMessage(false,"Das Android-Offline-Sprachmodell lässt sich auf diesem Gerät "+
        "nicht über die unterstützte Android-API installieren. Bitte schriftlich fortfahren.");
      return;
    }
    offlineModelRequestActive=true;
    microphone.setEnabled(false);
    try{
      if(downloadRecognizer!=null){downloadRecognizer.destroy();downloadRecognizer=null;}
      downloadRecognizer=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
      downloadRecognizer.setRecognitionListener(new RecognitionListener(){
        @Override public void onReadyForSpeech(Bundle b){}
        @Override public void onBeginningOfSpeech(){}
        @Override public void onRmsChanged(float r){}
        @Override public void onBufferReceived(byte[] b){}
        @Override public void onEndOfSpeech(){}
        @Override public void onError(int e){}
        @Override public void onResults(Bundle b){}
        @Override public void onPartialResults(Bundle b){}
        @Override public void onEvent(int type,Bundle b){}
      });
      Intent german=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
      german.putExtra(RecognizerIntent.EXTRA_LANGUAGE,Locale.GERMAN.toLanguageTag());
      german.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
      german.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
      downloadRecognizer.triggerModelDownload(german,getMainExecutor(),new ModelDownloadListener(){
        @Override public void onProgress(int percent){
          state.setText("DEUTSCHES OFFLINE-SPRACHMODELL · "+percent+" %");
        }
        @Override public void onScheduled(){
          offlineModelRequestActive=false;
          state.setText("OFFLINE-SPRACHMODELL · VON ANDROID VORGEMERKT");
          addMessage(false,"Android hat den Offline-Download vorgemerkt, aber noch nicht abgeschlossen. "+
            "Die Mikrofontaste wird erst nach dem tatsächlichen Download funktionieren. "+
            "Für den nächsten Versuch die App später erneut öffnen.");
          microphone.setEnabled(true);
        }
        @Override public void onSuccess(){
          offlineModelRequestActive=false;
          state.setText("PRIVAT · LOKAL · SPRACHE DEUTSCH BEREIT");
          microphone.setEnabled(true);
          addMessage(false,"Android bestätigt: deutsches Offline-Sprachmodell ist verfügbar. "+
            "Tippe erneut auf das Mikrofon und sprich. Die erkannte Sprache bleibt zunächst im Eingabefeld, "+
            "bis du auf Senden tippst.");
        }
        @Override public void onError(int e){
          offlineModelRequestActive=false;
          microphone.setEnabled(true);
          state.setText("PRIVAT · LOKAL · OFFLINE");
          addMessage(false,"Android konnte das deutsche Offline-Sprachmodell nicht bereitstellen "+
            "(Download-Fehler "+e+"). Es wurde kein Cloud-Sprachdienst benutzt. "+
            "Die Texteingabe bleibt verfügbar.");
        }
      });
      state.setText("ANDROID · DEUTSCHES OFFLINE-SPRACHMODELL ANFORDERN");
    }catch(Exception e){
      offlineModelRequestActive=false;
      microphone.setEnabled(true);
      state.setText("PRIVAT · LOKAL · OFFLINE");
      addMessage(false,"Offline-Sprachpaket konnte nicht angefordert werden: "+
        e.getClass().getSimpleName()+". Bitte schreiben.");
    }
  }
  @Override public void onRequestPermissionsResult(int requestCode,String[] permissions,int[] grants){
    super.onRequestPermissionsResult(requestCode,permissions,grants);
    if(requestCode==MIC_PERMISSION&&grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED)startMicrophone();
  }
  @Override protected void onDestroy(){
    speechSessionSerial++;
    speechRecognitionActive=false;
    if(pendingSpeechRestart!=null){main.removeCallbacks(pendingSpeechRestart);pendingSpeechRestart=null;}
    if(recognizer!=null){recognizer.cancel();recognizer.destroy();}
    if(downloadRecognizer!=null){downloadRecognizer.cancel();downloadRecognizer.destroy();}
    if(tts!=null){tts.stop();tts.shutdown();}
    char[] pending=pendingArchivePhrase.getAndSet(null);
    if(pending!=null)java.util.Arrays.fill(pending,'\0');
    executor.shutdownNow();super.onDestroy();
  }
}
