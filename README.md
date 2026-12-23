# NinzZ Videoke (walang database, may phone remote)

## Files
- `index.html` — videoke player sa PC. Ang queue ay naka-save sa **browser (localStorage)** ng PC.
- `remote.html` — phone remote (search, reserve, play/pause/stop/next, volume).
- `api/search.py` — YouTube search + pag-check kung playable (embeddable).
- `local_server.py` — optional, para i-run sa PC imbes na Vercel.

## Paano gamitin
1. Buksan ang `https://YOUR-DOMAIN/` sa videoke PC. **I-click kahit saan sa page minsan** (para payagan ng browser ang tunog/autoplay).
2. Pindutin ang **📱 PHONE REMOTE (QR)** at i-scan gamit ang phone. (Kung hindi gumana ang QR: buksan ang `/remote.html` sa phone, ilagay ang Room at PIN.)
3. Naka-ready na: mag-search, mag-reserve, at kontrolin ang PC mula sa phone.

## Seguridad
- Direct phone ↔ PC ang koneksyon (WebRTC via PeerJS). Ang public PeerJS server ay pang-introduce lang ng dalawang device; nasa PC ang queue at playback.
- Random ang Room ID at may 6-digit PIN. Ang QR lang ang may PIN, at itinatago ito sa address bar ng phone pagkabukas.
- May lockout pagkatapos ng 10 maling PIN sa loob ng 1 minuto, at hanggang 50 sabay-sabay na phone. Bawat phone ay may sariling connection at retry; naka-save ang Room/PIN sa browser para sa automatic reconnect. Huwag i-reset ang QR/PIN maliban kung gustong putulin ang lahat.
- Bawat reserve galing sa phone ay **ve-verify ulit ng PC** sa server; hindi tinatanggap ang hindi playable. Whitelist lang ang mga command.
- Ang sinumang may QR/PIN ay makakagamit ng remote. Pindutin ang **🔄 Reset QR/PIN** para putulin lahat ng phone.

## Deploy sa Vercel
1. I-upload sa GitHub at i-import sa Vercel. **Walang environment variables.** Puwede nang burahin ang Supabase.
2. Walang `requirements.txt` at walang Flask sa project; stdlib lang ang Python code. Naka-set ang `"framework": null` sa `vercel.json`.
3. Kung nag-error pa rin ng `FLASK_ENTRYPOINT_NOT_FOUND`: Vercel → Project → Settings → Build & Development Settings → **Framework Preset = Other**, tapos Redeploy.
4. Gamitin ang Vercel URL sa PC at phone (para parehong may `/api/search`).

## Local run (optional, walang i-install)
```
python local_server.py
```
Para sa phone: `HOST=0.0.0.0 python local_server.py` (Windows: `set HOST=0.0.0.0` muna), tapos buksan sa PC gamit ang LAN IP (hal. `http://192.168.1.10:5000`), hindi `localhost`.

## Limitasyon
- Kailangang bukas at online ang browser ng PC. Kailangan ng internet ang PC at phone.
- Walang TURN server: pinakamaaasahan kapag **parehong WiFi**. Sa mobile data na strict ang network, maaaring hindi maka-connect.
- Gumagamit ng PeerJS at QR library mula sa jsDelivr CDN (naka-pin ang version).
- Ang YouTube search ay nagbabasa ng YouTube page at puwedeng masira kapag nagbago ang YouTube.
- Bihirang kaso (age-restricted o region-blocked) ay mahuhuli na lang sa pag-play, kaya may auto-skip.

## Connection notes
Signaling reconnect does not intentionally close healthy data channels. Phones retry automatically using saved credentials; a browser may suspend a background tab. Internet outages, NAT restrictions, browser suspension, or public signaling service failures can still interrupt connections. For reliable cross-network use, configure a managed signaling service and TURN relay; the current project uses the default PeerJS service. All phones control the same playback and queue.
