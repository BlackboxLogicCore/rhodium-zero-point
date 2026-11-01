# Rhodium Germany — native owner Android agent (private research)

This prototype is **not the Mama-Box**. The registered foreground service is
`HeartbeatService`: it posts a small HMAC-SHA256-authenticated read-only status
to the existing private Tailscale HTTPS receiver. It exposes no command,
shell, file-browsing, update or Mama promotion endpoint. There are no
third-party runtime libraries.

It displays an Android Keystore-backed device-identity SHA-256 fingerprint.
The operator explicitly enables the foreground service. Its existing
32-byte enrollment secret is imported into Android Keystore; this update
does not rotate the secret, change its alias, or add an enrollment method.
The boot receiver preserves the existing owner opt-in and Android policy.

### Observable heartbeat status

The notification uses a static shield and opens the existing activity when
tapped. Activity and expanded notification show the latest attempted send,
the last HTTP 200 acknowledgement, retry/error status, and stale results.
An accepted result is current for at most 90 seconds; sending without a
result becomes stale after 15 seconds. A failed newer attempt never uses an
earlier success as its current status. Freshness uses monotonic time inside
the current process; saved state cannot restore a running/accepted claim
after process death, and wall-clock changes cannot revive old success.
HTTP 200 acknowledges **only one
heartbeat**, not an authenticated Mama command channel or an installation.

The historical `OwnerService` source is retained but is not registered in
the manifest or started by the activity. Its ECDSA `/health` listener is not
the active service shown in the owner's screenshot.

### Build and update limits

The package ID stays `de.rhodiumgermany.owneragent`, version code increases
to 2. An in-place update requires the installed application's signing key.
Never uninstall the existing app to bypass a signing conflict: its private
enrollment and Android Keystore identity must be retained. A new private CI
debug signature is not evidence of compatibility with the installed build.
Do not upload private owner keys to GitHub or include them in reports.

Dependency-free behavior checks live in `HeartbeatStatusSelfTest.java`;
private CI runs them before compiling the complete Android app and records
the resulting APK's SHA-256 and signing certificate metadata.

**No unattended background execution is claimed**: foreground service
and Android battery policies may stop it. This is not a customer-ready
security product or an independent copy of the Windows Mama-Box.
All validation must be performed on the owner's Android handset with
non-sensitive data.
