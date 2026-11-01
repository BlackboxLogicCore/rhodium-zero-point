package de.rhodiumgermany.owneragent;

import java.text.DateFormat;
import java.util.Date;
import java.util.Locale;

/** A receiver acknowledgement describes one heartbeat, never Mama access. */
public final class HeartbeatStatus {
  public enum Phase { STOPPED, WAITING, SENDING, ACCEPTED, RETRY, STALE }
  private static final long FRESH_MS = 90000L;
  private static final long SEND_MS = 15000L;
  private HeartbeatStatus() {}

  public static final class Snapshot {
    public final Phase phase;
    private final String result;
    private final long attempt;
    private final long accepted;
    private Snapshot(Phase phase, String result, long attempt, long accepted) {
      this.phase = phase; this.result = result;
      this.attempt = attempt; this.accepted = accepted;
    }
    public String headline() {
      switch (phase) {
        case STOPPED: return "Eigentümer-Agent gestoppt";
        case WAITING: return "Warte auf einen neuen Statusversuch";
        case SENDING: return "Statusmeldung wird gesendet";
        case ACCEPTED: return "Letzte Statusmeldung vom Tresor angenommen";
        case RETRY: return "Keine Annahme · erneuter Versuch folgt";
        default: return "Keine aktuelle Statusbestätigung";
      }
    }
    public String details() {
      String text = headline();
      if (phase == Phase.RETRY) text += "\n" + failureText(result);
      if (attempt > 0) text += "\nLetzter Versuch: " + time(attempt);
      if (accepted > 0) text += "\nLetzte Annahme: " + time(accepted);
      return text + "\nNur Statusmeldungen; keine Mama-Übernahme.";
    }
  }

  private static String time(long value) {
    return DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.MEDIUM,
        Locale.GERMANY).format(new Date(value));
  }
  private static String failureText(String result) {
    if (result.startsWith("HTTP_")) return "Tresor antwortet mit " + result.replace('_', ' ');
    if (result.contains("Timeout")) return "Zeitüberschreitung beim Statusversuch";
    if (result.contains("UnknownHost")) return "VPN-Ziel nicht gefunden";
    if (result.contains("ConnectException")) return "Status-Empfänger nicht erreichbar";
    if (result.contains("SSL")) return "Gesicherte Verbindung fehlgeschlagen";
    return "Statusversuch fehlgeschlagen";
  }

  public static Snapshot evaluate(boolean enabled, boolean running, String result,
      long lastAttemptWall, long lastAcceptedWall, long lastAttemptElapsed,
      long lastAcceptedElapsed, long nowElapsed) {
    String code = result == null ? "WAITING" : result;
    Phase phase;
    if (!enabled) phase = Phase.STOPPED;
    else if (!running || "WAITING".equals(code)) phase = Phase.WAITING;
    else if (lastAttemptElapsed <= 0 || lastAttemptElapsed > nowElapsed) phase = Phase.STALE;
    else if ("SENDING".equals(code))
      phase = nowElapsed - lastAttemptElapsed <= SEND_MS ? Phase.SENDING : Phase.STALE;
    else if (nowElapsed - lastAttemptElapsed > FRESH_MS) phase = Phase.STALE;
    else if ("PASS".equals(code) && lastAcceptedElapsed == lastAttemptElapsed)
      phase = Phase.ACCEPTED;
    else if (code.startsWith("HTTP_") || code.startsWith("RETRY_")) phase = Phase.RETRY;
    else phase = Phase.STALE;
    return new Snapshot(phase, code, lastAttemptWall, lastAcceptedWall);
  }
}
