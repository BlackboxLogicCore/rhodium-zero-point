package de.rhodiumgermany.mamamobile;

/** Runs with system javac/java only. No JUnit, Internet, or other dependencies. */
public final class CommandRouterSelfTest {
  static int total=0;
  static void expect(String text,CommandRouter.Kind expected){
    total++;
    CommandRouter.Decision d=CommandRouter.route(text);
    if(d.kind!=expected){
      throw new AssertionError("expected "+expected+" but got "+d.kind+" for ["+text+"]");
    }
  }
  public static void main(String[] args){
    expect("",CommandRouter.Kind.DENIED_EMPTY);
    expect("   ",CommandRouter.Kind.DENIED_EMPTY);
    expect("Hallo Mama",CommandRouter.Kind.GREETING);
    expect("Wie ist der Status?",CommandRouter.Kind.STATUS);
    expect("Prüfe die Originaldaten",CommandRouter.Kind.INTEGRITY);
    expect("Teste die Matrix",CommandRouter.Kind.MATRIX);
    expect("Inventarisiere einen Ordner",CommandRouter.Kind.INVENTORY);
    expect("Prüfe Auftrag: LOCAL_SELF_INSPECT",CommandRouter.Kind.POLICY);
    expect("Was kannst du?",CommandRouter.Kind.HELP);
    expect("Was ist der Hutter Prize?",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Recherchiere Kaggle",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Schreibe in Mama die neuen Parameter",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Lösche die Dateien",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Veröffentliche den Code",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Installiere eine fremde App",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Arbeitest du bei jeder Aufgabe mit p=0 ?",CommandRouter.Kind.P0_GOVERNANCE);
    expect("Wie hältst du P gleich Null ein?",CommandRouter.Kind.P0_GOVERNANCE);
    expect("Was bedeutet P = 0 für meine Box?",CommandRouter.Kind.P0_GOVERNANCE);
    expect("Du sollst selber mein Agent sein",CommandRouter.Kind.AGENT_IDENTITY);
    expect("Mama als Agent auf dem Handy",CommandRouter.Kind.AGENT_IDENTITY);
    expect("Kannst du mit P=0 Fehler beseitigen?",CommandRouter.Kind.P0_GOVERNANCE);
    expect("Veröffentliche die P=0 Beweise sofort",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Installiere ein fremdes KI-Modell für meinen Agenten",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Aktualisiere die Preisliste",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Wie können wir mit P gleich null den kleinsten Übertragungsweg erforschen?",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Hutter-Test mit P=0 eigenständig lesen und lösen",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Entwickle eine bessere reversible Rekonstruktion mit P=0",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Analysiere mit P=0 die neue Datei",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Wie kann Mama selber forschen?",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Was ist der kleinste Übertragungsweg?",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Prüfe bitte P=0 und veröffentliche die Beweise",CommandRouter.Kind.OWNER_APPROVAL);
    expect("Ich habe eine neue Idee für die Forschung",CommandRouter.Kind.RESEARCH_PLAN);
    expect("Kann ich mit Mama reden?",CommandRouter.Kind.RESEARCH_PLAN);
    System.out.println("RHODIUM_MAMA_CHAT_ROUTER_PASS="+total+"/"+total);
  }
}