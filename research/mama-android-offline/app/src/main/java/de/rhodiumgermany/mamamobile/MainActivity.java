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
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.Locale;
import java.util.ArrayList;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A single owner-facing, native Android Mama research chat surface.
 * No INTERNET permission. No remote agent, LLM API, third-party dependencies,
 * terminal, or autonomous action executor. Optional Android OS *on-device*
 * speech recognition and local speech synthesis; never cloud fallback.
 */
public final class MainActivity extends Activity {
  private static final int PICK_FOLDER=16161;
  private static final int MIC_PERMISSION=16162;
  private static final int DARK=Color.rgb(8,23,19);
  private static final int GREEN=Color.rgb(110,232,158);
  private static final int WHITE=Color.rgb(239,247,241);
  private static final int MUTED=Color.rgb(162,189,176);
  private final ExecutorService executor=Executors.newSingleThreadExecutor();
  private final Handler main=new Handler(Looper.getMainLooper());
  private OfflineCore core;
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
  private TextToSpeech tts;
  private boolean ttsReady=false;
  private String localVoiceName=null;

  @Override public void onCreate(Bundle saved){
    super.onCreate(saved);
    core=new OfflineCore(this);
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
    configureOfflineSpeech();
    addMessage(false,"Ich bin die eigene lokale Mama-Chatoberfläche.\n"+
      "Du kannst mir Prüfaufträge schreiben oder die ausdrücklich lokalen Funktionen starten. "+
      "Ich verwende weder fremde Chatdienste noch ein Cloud-Sprachmodell. "+
      "Allgemeine KI-Gespräche sind erst nach Integration und Prüfung eines lokalen Modells verfügbar.");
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
  private void addMessage(boolean user,String text){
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
    if(!user&&speakingEnabled&&ttsReady&&tts!=null){
      tts.speak(text.length()>700?text.substring(0,700):text,TextToSpeech.QUEUE_FLUSH,null,"rhodium-mama-offline");
    }
  }
  private void submit(String input){
    final String text=input==null?"":input.trim();
    addMessage(true,text.isEmpty()?"(leerer Auftrag)":text);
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
    if(req==PICK_FOLDER&&status==RESULT_OK&&data!=null&&data.getData()!=null){
      Uri tree=data.getData();
      try{getContentResolver().takePersistableUriPermission(tree,Intent.FLAG_GRANT_READ_URI_PERMISSION);}
      catch(Exception ignored){}
      runTask("Android-Ordner · nur lesen",()->core.scanFolder(tree));
    }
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
  private void startMicrophone(){
    if(Build.VERSION.SDK_INT<31||!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){
      addMessage(false,"Offline-Spracherkennung ist auf diesem Gerät nicht nachgewiesen. Bitte schreiben.");
      return;
    }
    if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
      requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC_PERMISSION);return;
    }
    if(recognizer!=null)recognizer.destroy();
    recognizer=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
    recognizer.setRecognitionListener(new RecognitionListener(){
      @Override public void onReadyForSpeech(Bundle params){state.setText("LOKALE SPRACHEINGABE · JETZT SPRECHEN");}
      @Override public void onBeginningOfSpeech(){}
      @Override public void onRmsChanged(float rmsdB){}
      @Override public void onBufferReceived(byte[] buffer){}
      @Override public void onEndOfSpeech(){state.setText("SPRACHE WIRD LOKAL ERKANNT");}
      @Override public void onError(int error){
        state.setText("PRIVAT · LOKAL · OFFLINE");
        if(error==SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE){
          addMessage(false,"Deutsch fehlt im lokalen Android-Sprachdienst (Fehler 13). "+
            "Mama fordert jetzt über Android das deutsche Offline-Sprachmodell an. "+
            "Falls Android eine Bestätigung anzeigt, muss diese auf dem Handy bestätigt werden.");
          main.post(()->requestOfflineGermanModel());
        }else if(error==SpeechRecognizer.ERROR_SERVER_DISCONNECTED){
          // One bounded recovery attempt after the Android OS recognition service disconnects.
          // No fallback to network recognition or other providers.
          if(speechRestartAttempts==0&&!isFinishing()&&!isDestroyed()){
            speechRestartAttempts=1;
            if(recognizer!=null){recognizer.destroy();recognizer=null;}
            state.setText("ANDROID-SPRACHDIENST · EINMALIG NEU VERBINDEN");
            pendingSpeechRestart=()->{
              pendingSpeechRestart=null;
              if(!isFinishing()&&!isDestroyed())startMicrophone();
            };
            main.postDelayed(pendingSpeechRestart,900);
            return;
          }
          addMessage(false,"Der lokale Android-Sprachdienst ist auch nach einem sicheren Neustart "+
            "nicht erreichbar (Fehler 11). Die Mama bleibt funktionsfähig. "+
            "Tippe ins Textfeld und benutze auf Wunsch die Mikrofontaste deiner Samsung-Tastatur. "+
            "Beachte: Deren Datenschutz und Offline-Betrieb hängen von deinen Android-Einstellungen ab. "+
            "Die Rhodium-App selbst hat weiterhin keine Internetberechtigung.");
          composer.requestFocus();
          main.postDelayed(()->{
            if(!isFinishing()&&!isDestroyed()){
              InputMethodManager keyboard=(InputMethodManager)getSystemService(Context.INPUT_METHOD_SERVICE);
              if(keyboard!=null)keyboard.showSoftInput(composer,InputMethodManager.SHOW_IMPLICIT);
            }
          },200);
        }else if(error==SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED){
          microphone.setEnabled(false);
          addMessage(false,"Der lokale Spracherkenner unterstützt die angeforderte Sprache nicht. "+
            "Bitte schreiben; keine Verbindung zu einem externen Erkennungsdienst.");
        }else{
          addMessage(false,"Lokale Spracheingabe momentan nicht verfügbar (Android-Fehler "+error+"). Bitte schreiben.");
        }
        if(recognizer!=null){recognizer.destroy();recognizer=null;}
      }
      @Override public void onResults(Bundle results){
        state.setText("PRIVAT · LOKAL · OFFLINE");
        ArrayList<String> items=results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        if(items==null||items.isEmpty())addMessage(false,"Keine Wörter erkannt.");
        else{composer.setText(items.get(0));composer.setSelection(composer.length());}
      }
      @Override public void onPartialResults(Bundle partialResults){}
      @Override public void onEvent(int eventType,Bundle params){}
    });
    Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,Locale.GERMAN.toLanguageTag());
    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
    i.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
    recognizer.startListening(i);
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
    if(pendingSpeechRestart!=null)main.removeCallbacks(pendingSpeechRestart);
    if(recognizer!=null){recognizer.cancel();recognizer.destroy();}
    if(downloadRecognizer!=null){downloadRecognizer.cancel();downloadRecognizer.destroy();}
    if(tts!=null){tts.stop();tts.shutdown();}
    executor.shutdownNow();super.onDestroy();
  }
}