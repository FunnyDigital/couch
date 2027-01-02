# Couch

A private room for two — video calls, synced YouTube videos and movie nights, and two-player games. No accounts or ads. YouTube playback is optional and uses YouTube's embedded player. One room code, works on phone and desktop (installable as an app).

## Why it doesn't buffer

- **Video calls use a self-hosted LiveKit SFU.** LiveKit relays audio and video between participants and provides reconnect handling, adaptive video subscriptions, and simulcast. The camera requests 720p at 30 fps; the quality menu selects the highest published simulcast layer. Bitrate and resolution are adaptive, so these settings are targets rather than promises.
- **Movies are two independent streams.** You upload the file once to the server; each browser downloads its own copy with HTTP range requests (native seek-ahead buffering). Nobody is screen-sharing a compressed video, which is what makes movie nights buffer on other tools.
- **YouTube videos play in YouTube's embedded player.** Share a video link and both people get synchronized playback controls. Some videos disable playback on other websites.
- **Sync over WebSocket.** Play/pause/seek/speed events travel in milliseconds, and if one side ever buffers, the other side auto-pauses so you never drift apart.

## Quickstart (local)

Windows: double-click `start.bat`. macOS/Linux: `./start.sh`.

It installs the Python packages, builds the frontend, then serves everything at **http://localhost:8000** — one process, one URL.

Video calls also require a reachable LiveKit Server. For local development, start `livekit-server --dev --bind 0.0.0.0` in another terminal. In PowerShell, set these before starting Couch:

```powershell
$env:LIVEKIT_URL = "ws://localhost:7880"
$env:LIVEKIT_API_KEY = "devkey"
$env:LIVEKIT_API_SECRET = "secret"
.\start.bat
```

For Docker Compose, copy [.env.example](<./.env.example>) to `.env`, set a real LiveKit domain and generated API secret, then run `docker compose up --build -d`. The domain must resolve publicly to this host, and the ports listed in the ZimaOS setup below must be reachable. For local development, use the LiveKit dev server instructions above instead.

## Using it

1. Open the site, enter a name, **Create a room**.
2. Copy the code or the invite link and send it to your partner.
3. **Call** — starts automatically; toggle mic/camera, adjust quality, drag your own preview anywhere.
4. **Watch** — paste a YouTube link to watch it together, or switch to *Your videos* to upload an MP4/M4V/WebM/MKV file. Playback stays in sync, and your partner appears in a draggable corner bubble.
5. **Games** — Tic-Tac-Toe, Connect 4 and real-time Pong (first to 5).
6. **Chat** — text messages always work, even with the camera off.

## Movie files

MP4 with H.264/AAC is the most compatible. Two things worth knowing:

- If the server has `ffmpeg` installed (the Docker image includes it), MP4s with a misplaced `moov` atom are **fixed automatically** on upload (`-movflags +faststart`). Without that fix a browser must download the whole file before it can start playing.
- Each room's files live in `data/movies/<CODE>/`.
- Room records live in `data/rooms/`. Your browser remembers the last room and offers **Rejoin** on the welcome screen, so its video library remains available after reconnecting or restarting the server.

## Jellyfin

To browse and stream Jellyfin movies and episodes in **Watch**, configure these variables on the Couch server:

- `JELLYFIN_URL`: Jellyfin server address, for example `http://192.168.1.20:8096`.
- `JELLYFIN_API_KEY`: an API key created in Jellyfin's dashboard.

The Couch backend makes Jellyfin catalog and byte-range streaming requests on behalf of both viewers. The API key stays on the server and is not sent to either browser. In Docker Compose, set these values in the environment (or in a local `.env` file); both viewers need access to the Couch server, not direct network access to Jellyfin.

## Deploy to ZimaOS with Cloudflare Tunnel

For a ZimaOS host that already uses ports 80/443, keep Couch and LiveKit as separate Custom Apps and use the existing Cloudflare Tunnel for LiveKit's secure WebSocket signaling.

- Configure the tunnel public hostname `livekit.example.com` to route to `http://192.168.1.2:7880`. The LiveKit HTTP port stays private behind the tunnel.
- Set these environment variables on the Couch app, using the same key and secret configured on the LiveKit app:
  - `LIVEKIT_URL=wss://livekit.example.com`
  - `LIVEKIT_API_KEY`
  - `LIVEKIT_API_SECRET`
- Expose LiveKit's TCP fallback port `7881` and UDP mux port `7882` on the NAS. Forward TCP `7881` and UDP `7882` from the router to the NAS for calls from outside the home network. Cloudflare Tunnel carries the WebSocket signaling, not the WebRTC media UDP.
- Keep the existing Couch data volume, port, and other app settings when updating its image. Do not bind another proxy to host ports 80/443 or expose LiveKit TCP `7880` directly.
- Confirm `livekit.example.com` resolves publicly and the tunnel origin is reachable before testing calls. LiveKit must be able to validate its advertised public IP over the forwarded media port.

## Alternative: direct Caddy deployment

The Couch image is published to `ghcr.io/funnydigital/couch:latest` for x86 and ARM. This deployment runs Couch, LiveKit, and Caddy together. Caddy provides a publicly trusted TLS endpoint for LiveKit; LiveKit carries the call media.

Before installing, you need a domain name for LiveKit (for example, `livekit.example.com`) with a DNS `A` record pointing to your home public IP. Forward TCP ports **80, 443, and 7881**, and UDP ports **50000–50100**, from your router to the ZimaOS device. Make sure host ports 80 and 443 are not already used by another app or the ZimaOS interface. The UDP range is required for WebRTC media; Caddy obtains the TLS certificate for the LiveKit domain using ports 80/443.

Generate an API secret on your computer with Python:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

In ZimaOS, open **Apps → Custom App** and paste the compose YAML below. Replace both instances of `livekit.example.com` with your LiveKit domain and replace **both** occurrences of `REPLACE_WITH_THE_SAME_64_CHARACTER_SECRET` with the generated secret. Keep the API secret private.

```yaml
name: couch
services:
  couch:
    image: ghcr.io/funnydigital/couch:latest
    ports:
      - "4459:4459"
    environment:
      - SAN_IP=192.168.1.2
      - LIVEKIT_URL=wss://livekit.example.com
      - LIVEKIT_API_KEY=couch
      - LIVEKIT_API_SECRET=REPLACE_WITH_THE_SAME_64_CHARACTER_SECRET
    volumes:
      - /DATA/AppData/couch:/data
    restart: unless-stopped
  livekit:
    image: livekit/livekit-server:latest
    environment:
      LIVEKIT_CONFIG: |
        port: 7880
        log_level: info
        rtc:
          tcp_port: 7881
          port_range_start: 50000
          port_range_end: 50100
          use_external_ip: true
        keys:
          couch: REPLACE_WITH_THE_SAME_64_CHARACTER_SECRET
    ports:
      - "7881:7881/tcp"
      - "50000-50100:50000-50100/udp"
    restart: unless-stopped
  livekit-proxy:
    image: caddy:2-alpine
    command:
      - caddy
      - reverse-proxy
      - --from
      - livekit.example.com
      - --to
      - livekit:7880
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /DATA/AppData/couch/caddy:/data
      - /DATA/AppData/couch/caddy-config:/config
    restart: unless-stopped
```

Install, then open **https://192.168.1.2:4459** (replace with your NAS IP). Couch still uses its generated self-signed certificate, so each browser must accept that certificate warning once. LiveKit uses `wss://livekit.example.com` with a publicly trusted certificate from Caddy. Movies live in `/DATA/AppData/couch/movies`.

LiveKit needs public DNS and forwarded ports for calls across the internet. If ports 80/443 are already occupied, use an existing reverse proxy that can reach the `livekit` service on the Compose network, and configure it to proxy the LiveKit domain to port 7880 with WebSocket support and TLS. Remove the included Caddy service in that case; do not expose LiveKit's port 7880 directly to the internet.

For local development, use `livekit-server --dev --bind 0.0.0.0` and set Couch's `LIVEKIT_URL=ws://localhost:7880`, `LIVEKIT_API_KEY=devkey`, and `LIVEKIT_API_SECRET=secret`. These development credentials are not safe to expose to the internet.

## Networking notes

- Couch's WebSocket carries room, chat, game, and playback-sync messages. LiveKit relays call media; Couch continues to serve movie files.
- Configure `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` on Couch. Keep the API secret server-side. For internet calls, use a browser-reachable `wss://` URL with a valid certificate.
- LiveKit's embedded TURN server can be enabled for restrictive networks; a separate coturn deployment is optional. Follow LiveKit's [deployment](https://docs.livekit.io/transport/self-hosting/deployment.md) and [firewall](https://docs.livekit.io/transport/self-hosting/ports-firewall.md) guides to configure TLS and the required media ports.
- Starting performance targets to benchmark—not guarantees—are 720p/30 at up to 1.5 Mbps, 360p/24 at up to 500 kbps, and 180p/15 at up to 150 kbps. Treat network RTT below 150 ms as a regional test target, not a promised call latency. Actual bitrate, resolution, and delay depend on browser, device, network, and server location.
- It's a personal two-person app: there is no authentication. Anyone with the room code can join, and a room caps at 2 people. Don't expose it to the open internet without a reverse proxy + HTTPS.

## Development

Terminal 1: `cd backend && uvicorn main:app --reload --port 8000`
Terminal 2: `cd frontend && npm run dev` → http://localhost:5173 (proxies API/WS to 8000)

Stack: Vue 3 + Vite frontend (LiveKit client), FastAPI backend (room messaging, token generation, chunked uploads, range streaming), LiveKit SFU for media, Docker for deployment.
