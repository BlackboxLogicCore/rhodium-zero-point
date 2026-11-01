package de.rhodiumgermany.mamamobile;

import android.content.Context;
import org.json.JSONObject;
import org.json.JSONArray;
import java.util.Locale;
import java.util.regex.Pattern;

/** Owner-authored deterministic conversation core, not a large language model.
 * All output is local, grounded in local Rhodium test functions and policy.
 * No external research, web APIs, third-party AI, or arbitrary command execution.
 */
public final class OwnerConversationEngine {
  private final OfflineCore local;
  private final PrivateConversationStore memory;
  public OwnerConversationEngine(Context ctx)throws Exception{
    local=new OfflineCore(ctx);
    memory=new PrivateConversationStore(ctx);
  }
  public JSONArray recent()throws Exception{return memory.recent(50);}
  public String handle(String ownerText)throws Exception{
    if(ownerText==null)throw new IllegalArgumentException("AUFTRAG_LEER");
    String ask=ownerText.trim();
    if(ask.length()==0)return "Bitte gib einen Auftrag ein.";
    if(ask.length()>2000)return "Der Auftrag ist zu lang. Maximal 2.000 Zeichen.";
    memory.add("owner",ask);
    String answer;
    try{answer=generate(ask);}catch(Exception e){
      answer="BLOCKED: Der Auftrag konnte nicht sicher verarbeitet werden. "+
       "Die privaten Original-Boxen wurden nicht verändert. Fehlerklasse: "+
       e.getClass().getSimpleName();
    }
    memory.add("mama",answer);
    return answer;
  }
  private boolean has(String s,String...terms){
    for(String t:terms)if(s.contains(t))return true;
    return false;
  }
  private String generate(String ask)throws Exception{
    String q=ask.toLowerCase(Locale.ROOT).replace("ß","ss");
    if(has(q,"merke dir ","notiere ","merk dir ")){
      String note=ask.replaceFirst("(?i)^(merke dir|merk dir|notiere)\\s*:?\\s*","");
      if(note.isEmpty())return "Bitte nenne eine konkrete Notiz.";
      memory.add("note",note);
      return "Im verschlüsselten lokalen Rhodium-Gedächtnis gespeichert. "+
        "Die Notiz wurde weder an einen Server gesendet noch in der Windows-Mama geändert.";
    }
    if(has(q,"was hast du dir gemerkt","meine notizen","zeig die notizen")){
      JSONArray records=memory.recent(100);
      StringBuilder out=new StringBuilder("Privat gespeicherte Notizen:\n");
      int count=0;
      for(int i=0;i<records.length();i++){
        JSONObject row=records.getJSONObject(i);
        if("note".equals(row.optString("speaker"))){
          count++;out.append(count).append(". ").append(row.optString("message")).append("\n");
        }
      }
      return count==0?"Noch keine privaten Notizen vorhanden.":out.toString();
    }
    if(has(q,"wer bist du","was kannst du","was ist dein ziel","wie arbeitest du")){
      return "Ich bin der eigenständig geschriebene Rhodium-Mama-Android-Forschungsagent. "+
        "Aktuell kann ich offline mit dir schreiben, Aufträge einordnen, die "+
        "SHA-256-Integrität der neun gesicherten Kernquellen prüfen, die mobile "+
        "Matrix testen, lokale Nachweise erzeugen und Notizen geschützt speichern. "+
        "Ich bin noch kein frei formulierendes Sprachmodell und habe keine "+
        "automatische Internetrecherche oder Fernsteuerung der Windows-Mama. "+
        "Ich behaupte keine Fähigkeiten, die ich nicht nachweisen kann.";
    }
    if(has(q,"status","selbstinspektion","selbstprüfung","selbstpruefung","kern prüfen","kern pruefen","original prüfen")){
      JSONObject proof=local.selfInspect();
      String status=proof.optString("status");
      return "Lokaler Mama-Status: "+status+"\n"+
        "Ursprungssatz: "+proof.optInt("source_count")+" Dateien\n"+
        "SHA-256: "+proof.optString("sha256_source_integrity")+"\n"+
        "Plattform: Android, keine Windows-Programme ausgeführt.\n"+
        "P=0 ist eine Freigaberegel, keine bewiesene globale Null-Fehlerquote.\n"+
        "Für einen vollständigen Nachweis muss die Windows-Mama separat verglichen werden.";
    }
    if(has(q,"matrix")&&has(q,"test","prüf","pruef","starte","ausführ","ausfuehr","benchmark")){
      JSONObject proof=local.matrixTest();
      return "Lokaler Android-Matrix-Roundtrip: "+proof.optInt("passes")+"/"+proof.optInt("total")+
        " ("+proof.optString("status")+")\n"+
        "Bitidentität und SHA-256 wurden an den Testfällen verglichen.\n"+
        "Es handelt sich um die mobile Forschungsbijektion, nicht um einen "+
        "Nachweis der Gleichwertigkeit sämtlicher Windows-Matrixverfahren.";
    }
    if(has(q,"hutter","hutsch","hoot","kaggle","hutter prize","enwik")){
      return "Forschungsauftrag erkannt: Kompressions-/Benchmark-Recherche.\n"+
        "Prüfplan:\n1. Offizielle Aufgabenstellung, Datenlizenz, Eingabeformat "+
        "und Messregeln als Quellen sichern.\n2. Reproduzierbare Referenz "+
        "mit unveränderten Daten und SHA-256 anlegen.\n3. Eigene Rhodium-"+
        "Kandidaten ausschließlich im Forschungsbereich testen.\n4. "+
        "Komprimierte Dateigröße, Speicherverbrauch, Laufzeit und verlustfreie "+
        "Rückgewinnung vergleichen.\n5. Nur reproduzierbare Verbesserungen als "+
        "Kandidaten melden. Keine ungeprüfte Übernahme.\n"+
        "WICHTIG: Ich habe hier noch keinen aktuellen Internetabruf, keinen "+
        "Wettbewerbseintrag und keinen Benchmarklauf durchgeführt.";
    }
    if(has(q,"internet","recherch","such online","neueste","aktuellste","markt","quellen")){
      return "Ich kann die Recherche als Auftrag strukturieren. Aktuelle "+
        "Webseiten kann diese ausschließlich lokal laufende Android-Version "+
        "jedoch noch nicht abrufen. Ich werde keine aktuellen Marktpreise "+
        "oder Belege erfinden.\nNächste sichere Stufe: ein eigener Rhodium-"+
        "Quellenadapter mit ausdrücklich freigegebenem öffentlichen Lesezugriff, "+
        "Quellenangaben und unveränderlichen Prüfprotokollen.";
    }
    if(has(q,"p=0","p gleich null","niemals verschlechtern","verbessern","optimier")){
      return "P=0 bleibt unsere Nichtverschlechterungsregel: "+
        "Originale erhalten, Kandidaten isoliert entwickeln, Referenz "+
        "festhalten, zweimal unabhängig prüfen und nur mit Eigentümerfreigabe "+
        "übernehmen. Eine Verbesserung um 90 Prozent ist nicht pauschal "+
        "bewiesen; ich müsste sie für einen konkreten Benchmark messen.";
    }
    if(has(q,"löschen","loeschen","deinstallieren","freigeben","kaufen","zahlung","übernehmen","uebernehmen","veröffentlichen","veroeffentlichen")){
      return "BLOCKED – dieser Auftrag verändert möglicherweise geschützte "+
        "Daten, Programme oder externe Zustände. Keine automatische "+
        "Ausführung. Erst ein lesender Plan, genaue Zielangabe, "+
        "Integritätsprüfung und separate Eigentümerfreigabe.";
    }
    if(has(q,"hilfe","befehle","was soll ich machen")){
      return "Sag z. B.: »Prüfe den Status«, »Starte den Matrix-Test«, "+
        "»Plane einen Hutter-Test«, »Wie gilt P=0?«, "+
        "»Merke dir: ...« oder »Zeig meine Notizen«.\n"+
        "Alles läuft derzeit ohne fremde KI und ohne Internetzugriff.";
    }
    JSONObject plan=local.policyRoute(ask);
    JSONArray tasks=plan.getJSONArray("tasks");
    JSONObject first=tasks.getJSONObject(0);
    String decision=first.optString("decision");
    if("ANDROID_NATIVE_EQUIVALENT_AVAILABLE".equals(decision)){
      return "Auftrag erkannt: "+first.optString("capability")+
        "\nRichtlinienentscheidung: lokaler Forschungsbaustein vorhanden.\n"+
        "Der Auftrag wurde dabei nur klassifiziert und nicht automatisch "+
        "ausgeführt. Um die Prüfung auszuführen, sage beispielsweise "+
        "»Prüfe den Status« oder »Starte den Matrix-Test«.";
    }
    return "Ich habe deinen Text gespeichert und eine sichere "+
      "Auftragsklassifizierung durchgeführt.\nEntscheidung: "+decision+
      "\nIch kann diesen offenen Auftrag noch nicht als eigenständig "+
      "verstandene oder gelöste Frage ausgeben. Für freie Gespräche "+
      "brauche ich eine eigene trainierte Sprachintelligenz. "+
      "Unbekannte Aktionen bleiben ohne Ausführung.";
  }
}
