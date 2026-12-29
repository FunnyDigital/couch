# Couch

A private room for two — video calls, synced YouTube videos and movie nights, and two-player games. No accounts or ads. YouTube playback is optional and uses YouTube's embedded player. One room code, works on phone and desktop (installable as an app).

## Why it doesn't buffer

- **Video call is WebRTC peer-to-peer.** Your streams travel directly between your two devices (UDP), never through the server, so the call is as direct as your internet connection allows. The browser adapts to network conditions below the selected video bitrate cap. Balanced allows up to 2.5 Mbps; HD allows up to 4 Mbps and requests 1080p at 30 fps when the camera supports it. If a call stutters, choose *Data saver* (0.8 Mbps) — it lowers the video cap live without reconnecting.
- **Movies are two independent streams.** You upload the file once to the server; each browser downloads its own copy with HTTP range requests (native seek-ahead buffering). Nobody is screen-sharing a compressed video, which is what makes movie nights buffer on other tools.
- **YouTube videos play in YouTube's embedded player.** Share a video link and both people get synchronized playback controls. Some videos disable playback on other websites.
- **Sync over WebSocket.** Play/pause/seek/speed events travel in milliseconds, and if one side ever buffers, the other side auto-pauses so you never drift apart.

## Quickstart (local, one command)

Windows: double-click `start.bat`. macOS/Linux: `./start.sh`.

It installs the Python packages, builds the frontend, then serves everything at **http://localhost:8000** — one process, one URL.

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

## Deploy to ZimaOS (one-click)

The image is built automatically by GitHub Actions on every push and published to the free GitHub container registry (`ghcr.io/funnydigital/couch:latest`, both x86 and ARM). The container serves HTTPS on port 4459 with a self-signed certificate it generates on first start — HTTPS is required, because browsers only allow camera/microphone access on secure connections.

In ZimaOS: open **Apps → Custom App** and paste:

```yaml
name: couch
services:
  couch:
    image: ghcr.io/funnydigital/couch:latest
    ports:
      - "4459:4459"
    environment:
      - SAN_IP=192.168.1.2
    volumes:
      - /DATA/AppData/couch:/data
    restart: unless-stopped
```

Install, then open **https://192.168.1.2:4459** (use your NAS IP). The first time, each browser warns about the self-signed certificate — choose *Advanced → Proceed* once per device; after that the camera works and the warning is gone. Movies live in `/DATA/AppData/couch/movies`.

Local runs stay plain HTTP: `localhost` is already treated as secure by browsers, so no certificate is needed there.

## Networking notes

- The server only relays tiny control messages (signals, sync, game moves). Video and movie data never touch it beyond serving the file.
- WebRTC uses Google's free public STUN servers. This works for the vast majority of home/4G connections. If one of you sits behind a very strict NAT or corporate firewall, peer-to-peer may fail; the fix is a TURN server (e.g. self-hosted coturn on the same box) added to `webrtc.js`.
- TURN improves the chance of connecting through restrictive networks; it does not make an already-direct call sharper and can add relay latency. An SFU such as LiveKit or mediasoup is more useful if the app later needs group calls and per-viewer adaptive video layers.
- It's a personal two-person app: there is no authentication. Anyone with the room code can join, and a room caps at 2 people. Don't expose it to the open internet without a reverse proxy + HTTPS.

## Development

Terminal 1: `cd backend && uvicorn main:app --reload --port 8000`
Terminal 2: `cd frontend && npm run dev` → http://localhost:5173 (proxies API/WS to 8000)

Stack: Vue 3 + Vite frontend, FastAPI backend (WebSocket signaling, chunked uploads, range streaming), Docker for deployment.
