# Security
Sign-in design: `documentation/security/authentication.md`. Roles: `documentation/security/permissions.md`.

## In place
- Staff sign-in needs password, authenticator code and email code; no session exists before all three.
- Passwords hashed; email codes and recovery codes stored hashed; authenticator secrets encrypted.
- Deny-by-default API permissions, CSRF, rate limits, lockout, idle and absolute session expiry, append-only audit log.
- Payments confirmed only from a verified signature plus the gateway's own record; amounts computed on the server.
- Uploads: type allow-list, content signature checks, archive traversal/bomb checks, private storage, permission-checked
  download. Uploaded code is never executed.
- AI service on a private network with token and signature checks; submissions are treated as untrusted text.
- QR codes carry a random token only, in the URL fragment so it is not logged. Check-in is staff only.

## Known limitations (fix or accept before launch)
- **No antivirus scanning** of uploaded files. Add ClamAV or a scanning service; open downloads with care until then.
- No full Content-Security-Policy for scripts (only framing, object, base and form restrictions).
- Prompt-injection defences reduce, but cannot remove, the risk; a person must read every AI report.
- No independent penetration test or load test.
- Staff sign-in codes are still sent during the request, on purpose: the code is never stored, so it cannot be queued.
- Database uses one application role; backups are not encrypted by the supplied script.

## Secrets
Only in `.env` or a secret manager. Rotate anything exposed. Report issues privately to the Teklozy organising team.
