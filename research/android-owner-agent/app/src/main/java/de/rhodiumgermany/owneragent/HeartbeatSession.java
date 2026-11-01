package de.rhodiumgermany.owneragent;

/** Current-process evidence only. Persisted success is history, not liveness. */
public final class HeartbeatSession {
  private boolean running;
  private String result = "WAITING";
  private long attemptWall;
  private long acceptedWall;
  private long attemptElapsed;
  private long acceptedElapsed;

  public synchronized void start(long historicalAcceptedWall) {
    running = true;
    result = "WAITING";
    attemptWall = 0;
    acceptedWall = historicalAcceptedWall;
    attemptElapsed = 0;
    acceptedElapsed = 0;
  }
  public synchronized void stop() { running = false; }
  public synchronized boolean record(String code, long wall, long elapsed) {
    if (!running) return false;
    result = code;
    attemptWall = wall;
    attemptElapsed = elapsed;
    if ("PASS".equals(code)) {
      acceptedWall = wall;
      acceptedElapsed = elapsed;
    }
    return true;
  }
  public synchronized HeartbeatStatus.Snapshot snapshot(boolean enabled, long nowElapsed) {
    return HeartbeatStatus.evaluate(enabled, running, result, attemptWall,
        acceptedWall, attemptElapsed, acceptedElapsed, nowElapsed);
  }
}
