# QR-only Cloudflare remote

The Worker endpoint is https://videoke2.yhiets.workers.dev/remote. The website remains on Vercel. No Supabase or phone PIN is required. The QR contains a secret invitation; share it only with trusted people. It stays the same while TOKEN_SECRET is unchanged. Changing TOKEN_SECRET revokes all existing phone sessions and QR invitations.

## GitHub / Cloudflare
1. Extract the ZIP and upload its contents to the existing GitHub repository (not the ZIP itself). Preserve the cloudflare folder.
2. In Cloudflare Workers & Pages > videoke2 > Settings > Variables and Secrets, set ALLOWED_ORIGIN (text) to the exact origin of your deployed Vercel site, e.g. https://your-project.vercel.app (no trailing slash). Also set HOST_KEY (secret, random 24+ characters) and TOKEN_SECRET (secret, random 32+ characters). Use different random values. Do not put secrets in GitHub. No ROOM_PIN is needed.
3. IMPORTANT: cloudflare/wrangler.toml contains a placeholder ALLOWED_ORIGIN. Replace it with your actual Vercel origin before deploying, or remove the [vars] section and manage ALLOWED_ORIGIN in the dashboard; ensure the deployment preserves your dashboard variables (Wrangler keep_vars = true). Redeploy the Worker. For Git builds set root directory cloudflare and deploy command npx wrangler deploy. If your existing Worker is named videoke2, keep the name in wrangler.toml as videoke2.
4. Deploy the updated website on Vercel. Open it on the PC, open Phone Remote, select Configure Cloud Host, enter HOST_KEY. The QR appears after successful cloud authentication. HOST_KEY is stored in the PC browser session only; enter again after the session ends. Never share it with phone users.
5. Scan the QR on each phone. No PIN is typed. Each browser saves its own session. PC and phones need internet; keep PC page open. Browser data deletion requires rescanning. QR is a bearer invitation, not public: anyone with a copy can control the remote. To revoke access rotate TOKEN_SECRET and rescan the new QR on trusted phones. A new QR is generated on the next host poll.

This is HTTP polling, not a persistent WebSocket. Browser sleep and network outages can interrupt polling. Free usage limits apply. Test with two phones on different networks after deployment. Live deployment and device tests are not performed by the local syntax checks.
