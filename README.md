# NinzZ Videoke — Cloudflare remote

- `index.html`: PC player and queue (saved in browser).
- `remote.html`: phone search, reserve and controls.
- `api/search.py`: Vercel Python endpoint for YouTube search and playability checks.
- `cloudflare/`: Worker and SQLite Durable Object for remote messaging.
- `local_server.py`: optional local web server; Cloudflare still required for remote.

See **CLOUDFLARE_SETUP.md** for deployment. Supabase and PeerJS are not required for remote messaging. The PC must remain open and online. The QR contains the PIN; share only with trusted people. The website and Worker require separate deployment and configuration. The YouTube player and search still require internet access.


Host security: the PC owner enters HOST_KEY once to pair that browser. The secret remains in Cloudflare and is never embedded in public website code. The browser stores only the derived host session token.
