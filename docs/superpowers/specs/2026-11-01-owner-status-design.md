# Existing Android owner agent: observable heartbeat status

The owner requested autonomous completion of the Mama integration and reported a continuously animated upload notification. The existing Android owner app sends signed read-only heartbeats to its existing private HTTPS receiver; it has no Mama promotion endpoint. Its fixed upload icon is unrelated to transfer progress and its saved HTTP results are not displayed.

Repair the existing app rather than create another agent: use one static notification icon; update notification and activity after each heartbeat; distinguish waiting, bounded sending, accepted response, retry, stale information and stopped service. Preserve the package ID, key alias/enrollment, receiver, TLS/signature protocol, permissions, owner opt-in and read-only scope. A recent HTTP 200 acknowledges only a heartbeat, never a Mama update.

No device install, key replacement, live Mama modification, new shell or import endpoint. Before recommending an in-place update, compare build signing provenance when available; Android must preserve the existing private app data. An unavailable target connection remains an explicit deployment limit.

Use Android SDK and Java standard library only. Test actual state evaluation with boundary timestamps, prior successful results followed by failures, stale/future data and stop/restart intent. Compile the complete app in private CI; do not describe compilation as a device acceptance test.
