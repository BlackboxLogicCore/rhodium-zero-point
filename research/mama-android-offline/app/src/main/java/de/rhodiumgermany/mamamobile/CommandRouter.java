package de.rhodiumgermany.mamamobile;

import java.text.Normalizer;
import java.util.Locale;

/**
 * Explicit, auditable local intent router. This is NOT an LLM:
 * unknown input never triggers external commands, network, or model calls.
 */
public final class CommandRouter {
  public enum Kind { GREETING, HELP, STATUS, INTEGRITY, MATRIX, INVENTORY,
    POLICY, RESEARCH_PLAN, INTERNET_UNAVAILABLE, UNSUPPORTED, DENIED_EMPTY, OWNER_APPROVAL }

  public static final class Decision {
    public final Kind kind;
    public final String answer;
    public final boolean requiresConfirmation;
    Decision(Kind kind,String answer,boolean requiresConfirmation){
      this.kind=kind;this.answer=answer;this.requiresConfirmation=requiresConfirmation;
    }
  }
  private static Decision answer(Kind kind,String body){return new Decision(kind,body,false);}
  private static String norm(String x){
    String s=Normalizer.normalize(x==null?"":x,Normalizer.Form.NFC)
      .toLowerCase(Locale.ROOT).replaceAll("\\s+"," ").trim();
    return s.replace('ä','a').replace('ö','o').replace('ü','u');
  }
  private static boolean containsAny(String s,String... terms){
    for(String term:terms)if(s.contains(term))return true;
    return false;
  }
  public static Decision route(String input){
    String s=norm(input);
    if(s.isEmpty())return answer(Kind.DENIED_EMPTY,"Bitte gib eine Frage oder einen Auftrag ein. Es wurde nichts ausgeführt.");
    if(containsAny(s,"losche","loesch","entfern","reset","formatier","ubernehm","schreib in mama","schreibe in mama","schreibe in die mama",
      "ander die mama","ander die arbeiterbox","veroffentlich","sende email","kaufe","bezahl","installiere",
      "starte einen prozess","shell","powershell","fuhre befehl")){
      return new Decision(Kind.OWNER_APPROVAL,
        "Dieser Auftrag würde einen geschützten Zustand verändern. "+
        "Die mobile Mama führt ihn nicht automatisch aus. "+
        "Prüfung und ausdrückliche Eigentümerfreigabe über den Tresor sind erforderlich.",true);
    }
    if(containsAny(s,"hutter","huts","kaggle","benchmark recherch","internet recherch",
      "aktuelles im internet","neues auf dem markt","marktvergleich","webseite","website","suche online")){
      return answer(Kind.RESEARCH_PLAN,
        "Forschungsauftrag erkannt. Ich bin derzeit im Offline-Modus und kann keine aktuellen Webseiten abrufen. "+
        "Mein sicherer Prüfplan: 1. Offizielle Aufgabenstellung und Teilnahmebedingungen ermitteln. "+
        "2. Datensatz, Metrik, Baseline und Reproduzierbarkeit dokumentieren. "+
        "3. Einen getrennten Kandidaten im Forschungsbereich entwickeln. "+
        "4. Bitidentische Wiederherstellung und Geschwindigkeit mit SHA-256 und Vergleichsverfahren prüfen. "+
        "5. Nur belegte Verbesserungen der Mama zur Freigabe vorlegen. "+
        "Dies ist ein Plan, keine durchgeführte Internetrecherche.");
    }
    if(containsAny(s,"hallo","guten morgen","guten tag","guten abend","servus")){
      return answer(Kind.GREETING,
        "Hallo. Ich bin die lokale Rhodium-Mama-Oberfläche auf diesem Handy. "+
        "Ich kann offline den Originalzustand prüfen, Matrix-Nachweise ausführen, "+
        "Aufträge klassifizieren und einen ausgewählten Android-Ordner lesend inventarisieren. "+
        "Für offene Gespräche fehlt noch ein lokal ausgeführtes Sprachmodell.");
    }
    if(containsAny(s,"hilfe","was kannst","funktion","befehle","anleitung")){
      return answer(Kind.HELP,
        "Verfügbare Aufträge: 'Prüfe die Originaldaten', 'Teste die Matrix', "+
        "'Wie ist der Status?', 'Prüfe meinen Auftrag: LOCAL_SELF_INSPECT' "+
        "oder 'Inventarisiere einen Ordner'. "+
        "Die Original-Mama auf Windows und die Arbeiterbox bleiben unverändert. "+
        "Eine allgemeine Gesprächs-KI ist hier noch nicht implementiert.");
    }
    if(containsAny(s,"original","sha256","sha-256","integritat","kern prufen","selbstinspektion")){
      return answer(Kind.INTEGRITY,"Ich prüfe die neun originalen Quell- und Richtlinienbestände lokal mit SHA-256.");
    }
    if(containsAny(s,"matrix","roundtrip","zustandsspiegelung","bytegleich","bijektiv")){
      return answer(Kind.MATRIX,
        "Ich führe den separaten nativen Android-Matrix-Roundtrip aus. "+
        "Das ist kein Nachweis der Identität mit der ursprünglichen Windows-Matrix.");
    }
    if(containsAny(s,"ordner","dateiinventur","inventarisiere","duplikat")){
      return answer(Kind.INVENTORY,
        "Ich kann den von dir ausdrücklich ausgewählten Android-Ordner lesend prüfen. "+
        "Keine Datei wird gelöscht oder verändert.");
    }
    if(containsAny(s,"status","stand","verbindung","offline","online","bereit")){
      return answer(Kind.STATUS,
        "Rhodium Mama Mobile arbeitet hier lokal und ohne Netzberechtigung. "+
        "Originalintegrität und Matrix kannst du auf diesem Gerät erneut prüfen. "+
        "Der separate Owner-Verbindungsagent wird von dieser App nicht gesteuert. "+
        "Ein vollständiger Windows-Mama-Klon ist noch nicht vorhanden.");
    }
    if(containsAny(s,"prufe meinen auftrag","prufe auftrag","klassifiziere","policy","richtlinie","freigabe")){
      return answer(Kind.POLICY,
        "Ich prüfe den Auftragswortlaut anhand der mitgelieferten Mama-Richtlinien. "+
        "Dabei wird kein Windows-Befehl ausgeführt.");
    }
    if(containsAny(s,"wer bist du","bist du eine ki","wie schlau","denkst du","sprich mit mir")){
      return answer(Kind.HELP,
        "Ich bin eine selbst entwickelte Rhodium-Bedienoberfläche mit deterministischer Auftragslogik. "+
        "Ich gebe keine unabhängige allgemeine KI-Intelligenz vor. "+
        "Für freie Dialoge wird ein geprüftes lokales Sprachmodell benötigt.");
    }
    return answer(Kind.UNSUPPORTED,
      "Diesen freien Auftrag kann mein lokaler Kern noch nicht zuverlässig ausführen. "+
      "Ich habe nichts verändert. Formuliere einen der unterstützten Prüfaufträge oder nutze später den "+
      "freigegebenen Mama-Dialog mit lokalem Sprachmodell.");
  }
}