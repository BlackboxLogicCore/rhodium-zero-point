package de.rhodiumgermany.owneragent;

/** Dependency-free behavioral tests: never indicate an accepted heartbeat
 * without a recent successful result for the most recent attempt. */
public final class HeartbeatStatusSelfTest {
  private static int checks;
  private static void expect(String name, HeartbeatStatus.Phase want,
      boolean enabled, boolean running, String result, long attempt,
      long accepted, long now) {
    HeartbeatStatus.Snapshot actual = HeartbeatStatus.evaluate(
        enabled, running, result, 500000L, 500000L, attempt, accepted, now);
    if (actual.phase != want) {
      throw new AssertionError(name + ": wanted " + want + ", got " + actual.phase);
    }
    checks++;
  }
  public static void main(String[] args) {
    expect("stopped owner intent overrides previous success", HeartbeatStatus.Phase.STOPPED,
        false, true, "PASS", 100000, 100000, 100001);
    expect("enabled without running service awaits start", HeartbeatStatus.Phase.WAITING,
        true, false, "PASS", 100000, 100000, 100001);
    expect("new start does not reuse previous success", HeartbeatStatus.Phase.WAITING,
        true, true, "WAITING", 0, 100000, 100001);
    expect("current send has no accepted claim", HeartbeatStatus.Phase.SENDING,
        true, true, "SENDING", 100000, 90000, 100001);
    expect("send at deadline remains sending", HeartbeatStatus.Phase.SENDING,
        true, true, "SENDING", 100000, 90000, 115000);
    expect("expired send is stale", HeartbeatStatus.Phase.STALE,
        true, true, "SENDING", 100000, 90000, 115001);
    expect("recent accepted response", HeartbeatStatus.Phase.ACCEPTED,
        true, true, "PASS", 100000, 100000, 100001);
    expect("accepted at freshness boundary", HeartbeatStatus.Phase.ACCEPTED,
        true, true, "PASS", 100000, 100000, 190000);
    expect("old accepted response must not look current", HeartbeatStatus.Phase.STALE,
        true, true, "PASS", 100000, 100000, 190001);
    expect("future attempt cannot establish freshness", HeartbeatStatus.Phase.STALE,
        true, true, "PASS", 100001, 100001, 100000);
    expect("zero timestamps cannot establish success", HeartbeatStatus.Phase.STALE,
        true, true, "PASS", 0, 0, 100000);
    expect("earlier success cannot confirm latest attempt", HeartbeatStatus.Phase.STALE,
        true, true, "PASS", 100000, 90000, 100001);
    expect("authorization rejection overrides historical success", HeartbeatStatus.Phase.RETRY,
        true, true, "HTTP_401", 100000, 90000, 100001);
    expect("forbidden is not accepted", HeartbeatStatus.Phase.RETRY,
        true, true, "HTTP_403", 100000, 90000, 100001);
    expect("server failure is not accepted", HeartbeatStatus.Phase.RETRY,
        true, true, "HTTP_500", 100000, 90000, 100001);
    expect("timeout is not accepted", HeartbeatStatus.Phase.RETRY,
        true, true, "RETRY_SocketTimeoutException", 100000, 90000, 100001);
    expect("stale retry is reported as stale", HeartbeatStatus.Phase.STALE,
        true, true, "RETRY_IOException", 100000, 90000, 190001);
    expect("unknown persisted result does not establish success", HeartbeatStatus.Phase.STALE,
        true, true, "UNKNOWN", 100000, 100000, 100001);
    expect("missing persisted result does not establish success", HeartbeatStatus.Phase.WAITING,
        true, true, null, 0, 0, 100001);
    expect("future sending timestamp is stale", HeartbeatStatus.Phase.STALE,
        true, true, "SENDING", 100001, 90000, 100000);
    HeartbeatStatus.Snapshot rolledBackClock = HeartbeatStatus.evaluate(
        true, true, "PASS", 100000, 100000, 100000, 100000, 190001);
    if (rolledBackClock.phase != HeartbeatStatus.Phase.STALE)
      throw new AssertionError("wall clock correction cannot revive an expired acknowledgement");
    checks++;
    HeartbeatSession oldProcess = new HeartbeatSession();
    oldProcess.start(0);
    if (!oldProcess.record("PASS", 500000, 100000)
        || oldProcess.snapshot(true, 100001).phase != HeartbeatStatus.Phase.ACCEPTED)
      throw new AssertionError("live session must expose its own accepted result");
    checks++;
    HeartbeatSession newProcess = new HeartbeatSession();
    if (newProcess.snapshot(true, 100001).phase != HeartbeatStatus.Phase.WAITING)
      throw new AssertionError("new process cannot inherit current status from old preferences");
    checks++;
    newProcess.start(500000);
    if (newProcess.snapshot(true, 100002).phase != HeartbeatStatus.Phase.WAITING)
      throw new AssertionError("historical acknowledgement does not confirm a new session");
    checks++;
    oldProcess.stop();
    if (oldProcess.record("PASS", 600000, 100003)
        || oldProcess.snapshot(true, 100004).phase != HeartbeatStatus.Phase.WAITING)
      throw new AssertionError("late response cannot restart stopped session");
    checks++;
    newProcess.record("SENDING", 90000, 100005);
    if (newProcess.snapshot(true, 115006).phase != HeartbeatStatus.Phase.STALE)
      throw new AssertionError("wall clock rollback cannot keep sending fresh");
    checks++;
    newProcess.record("PASS", 90000, 115007);
    newProcess.record("HTTP_403", 91000, 115008);
    if (newProcess.snapshot(true, 115009).phase != HeartbeatStatus.Phase.RETRY)
      throw new AssertionError("new rejection overrides success in actual session");
    checks++;
    System.out.println("RHODIUM_OWNER_STATUS_BEHAVIOR=" + checks + "/" + checks + " PASS");
  }
}
