package de.rhodiumgermany.mamamobile;

import java.text.Normalizer;
import java.util.Locale;

/**
 * Explicit, auditable local intent router. This is NOT an LLM:
 * unknown input never triggers external commands, network, or model calls.
 */
public final class CommandRouter {
  public enum Kind { GREETING, HELP, STATUS, INTEGRITY, MATRIX, INVENTORY,
    POLICY, RESEARCH_PLAN, INTERNET_UNAVAILABLE, P0_GOVERNANCE, AGENT_IDENTITY, UNSUPPORTED, DENIED_EMPTY, OWNER_APPROVAL }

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
    // P0 is an invariant for ALL tasks, not an early return that swallows
    // an owner's actual research request when the words "P=0" occur.
    boolean researchGoal=containsAny(s,"hutter","enwik9","kaggle",
      "benchmark recherch","internet recherch","aktuelles im internet",
      "neues auf dem markt","marktvergleich","webseite","website","suche online",
      "recherchier","forsch","untersuch","analysier","vergleich",
      "verbesser","optimier","kleinsten ubertragungsweg","ubertragungsweg",
      "komprimier","verlustfrei","datenubertragung","entwickle eine");
    if(researchGoal){
      return answer(Kind.RESEARCH_PLAN,
        "Forschungsfrage unverändert angenommen. P=0 schützt den vorhandenen "+
        "geprüften Zustand; es ist keine garantierte Null-Fehlerquote. "+
        "Die Mama verwaltet den Originalauftrag im privaten Gespräch und kann "+
        "lokal gelesene Quellen mit SHA-256 belegen. "+
        "Ein eigenständiges allgemeines Forschungsmodell und der authentifizierte "+
        "Owner-Agent-Auftragskanal sind in dieser App noch nicht verfügbar. "+
        "Daher wird weder ein Forschungserfolg noch eine ausgeführte Internetrecherche "+
        "vorgetäuscht. Geschützte Originale bleiben unverändert.");
    }
    if(containsAny(s,"p=0","p = 0","p gleich null","p-null","p null",
      "niemals verschlechtern","fehlerquote null","fehlerquote 0")){
      return answer(Kind.P0_GOVERNANCE,
        "Ja: P=0 ist die Rhodium-Freigaberegel, bestehende geprüfte Zustände nicht zu verschlechtern. "+
        "Die Mama darf daraus aber keine automatische Null-Fehler-Garantie für jede neue Aufgabe ableiten. "+
        "Ich trenne Originale und Forschungskandidaten, prüfe SHA-256, Inversen und passende Benchmarks, "+
        "dokumentiere PASS/FAIL und blockiere ungeprüfte Übernahmen. "+
        "Änderungen an Mama oder Arbeiterbox brauchen zusätzlich deine ausdrückliche Freigabe. "+
        "Aktuell bin ich die lokale Forschungsoberfläche, keine vollständig autonome Mama-KI.");
    }
    if(containsAny(s,"mein agent sein","selber mein agent","mein eigener agent",
      "eigener agent","mama als agent","mama der agent","bist du mein agent","meine mutterbox als agent")){
      return answer(Kind.AGENT_IDENTITY,
        "Die Mama soll dein einziger persönlicher Agent sein. "+
        "Diese App ist derzeit ihre eigenentwickelte lokale Chat- und Prüfoberfläche; "+
        "sie steuert die ursprüngliche Windows-Mama noch nicht über eine freigegebene Verbindung "+
        "und hat noch kein allgemeines lokales Sprachmodell. "+
        "Ich gebe keine zweite fremde KI als Mama aus und ändere deine Originalboxen nicht automatisch.");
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
        "oder 'Inventarisiere einen Ordner'. Du kannst mich auch nach P=0 fragen. "+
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
    return answer(Kind.RESEARCH_PLAN,
      "Deine Frage bleibt als Originalauftrag im privaten Chat erhalten. "+
      "P=0: keine ungeprüften Änderungen, keine erfundenen Ergebnisse. "+
      "Ohne ein nachweislich vorhandenes lokales Forschungsmodell kann ich sie noch nicht "+
      "selbstständig wie eine professionelle Gesprächs-KI bearbeiten. "+
      "Falls du passende lokale Quellen importiert hast, suche ich nach Originalbelegen. "+
      "Ich habe nichts nach draußen gesendet.");
  }
}