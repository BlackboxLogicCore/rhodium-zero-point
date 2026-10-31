# Rhodium Germany — native owner Android agent (private research)

This prototype is **not the Mama-Box**. It is an owner-only, read-only
Android agent that binds a small HTTP status socket **only to Tailscale's
VPN interface**, requiring ECDSA P-256 signatures from an explicitly enrolled
owner public key. It has no arbitrary shell, no file-reading API, no
third-party runtime libraries and no data-exfiltration endpoint.

It displays an Android Keystore-backed device-identity SHA-256 fingerprint.
The operator must explicitly start the foreground service. Until the
owner public-key file is provisioned, the listener refuses to start.

### Development-only enrollment

Copy the public owner ECDSA SPKI DER key as **owner.der** into the app-private
files directory via ADB after installing the **debug build**. The private
owner signing key must remain protected on the owner workstation and never
be uploaded to GitHub.

Test request: GET /health on VPN IPv4 (100.64/10) port 18161 with
X-Rhodium-Date (Unix seconds), X-Rhodium-Nonce (random hex),
X-Rhodium-Signature (Base64 DER ECDSA signature).
Signed bytes (UTF-8): `RHODIUM-OWNER-V1\nGET\n/health\n{date}\n{nonce}`.

**No unattended background execution is claimed**: foreground service
and Android battery policies may stop it. This is not a customer-ready
security product or an independent copy of the Windows Mama-Box.
All validation must be performed on the owner's Android handset with
non-sensitive data.
