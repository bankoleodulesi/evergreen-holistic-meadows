# Holistic Touch website v1.1
Independent Python/HTML implementation inspired by the uploaded Aurora Prime v5 homepage, service cards, request form and admin workflow. Not a port of its entire commerce, account, payment or research system. Proposed mission/vision and illustrative photos require approval. US Eastern appointment timezone assumed. No real personal data or PHI in evaluation. No public deployment, patient portal, email delivery, payments, HIPAA certification or SG-SLCMS integration. SQLite contact data is unencrypted; loopback HTTP only; shared administrator password, no MFA, limited local rate limiting. Production requires a hardened hosting stack, individual accounts, privacy/legal review, abuse protection and security testing. Do not expose this server publicly.

## Windows PowerShell
Install Python 3.11+ (Windows may require `python -m pip install tzdata` for time zones). Extract ZIP, open terminal in extracted folder:
```
$env:HT_ADMIN_PASSWORD = Read-Host 'Choose a unique administrator password (12+ characters)'
python server.py --port 8080
```
Open http://127.0.0.1:8080 and staff portal http://127.0.0.1:8080/admin.html. Requests are saved in requests.db. Use synthetic contacts only. Static homepage can be previewed separately but booking requires server. No default credentials.

## Version 1.1
Refreshed visual palette, responsive 12-photo gallery, category filters, native modal photo viewer with Escape dismissal and focus restoration, and skip link. Existing database and booking APIs unchanged. Gallery photos are illustrative, not verified facility or staff images. No browser acceptance or accessibility certification performed.

## Version 1.2
My account at /account.html supports registration, login, logout and single-use recovery codes. Passwords use scrypt with random salts; recovery codes and customer session tokens are hashed. Recovery rotates the code and revokes sessions. Save the code offline. No email verification or delivery, no linkage to existing enquiries, no resident records. Local HTTP evaluation only; cookies lack Secure flag, rate limits are process-local, no production approval. Back up requests.db before upgrading; new tables are created on startup. Never run Python with -O (legacy validation uses assertions).

## Version 1.3 integration
Run the bundled SG-SLCMS on loopback port 8081 and this website on 8080. Follow the SG-SLCMS README for bootstrap and persistent MFA key. In SG-SLCMS, an authorised administrator creates a resident/family portal account with documented authority. Sign in to the website, then visit /family.html and supply separate care portal credentials. The bridge reads only portal-home and portal-read and attempts logout after each request. No persistent identity mapping or clinical database sharing. Enquiries submitted while signed in are tracked by the authenticated account, not by matching email; older anonymous enquiries are not linked. No live hosting or real patient data. Local HTTP only. The care portal is read-only from this website; use SG-SLCMS directly for messaging and visits.
