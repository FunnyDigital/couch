<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { state, on, off, serverNow } from '../store.js'
import { applyEvt, sendEvt } from '../sync.js'
import SvgIcon from '../icons.js'
import { makeDraggable } from '../drag.js'

const RATES = [1, 1.25, 1.5, 2]

const movies = ref([])
const current = ref(null)
const video = ref(null)
const wrap = ref(null)
const pipEl = ref(null)
const fileEl = ref(null)
const dragOver = ref(false)
const uploading = ref(false)
const pct = ref(0)
const uploadError = ref('')
const partnerBuffering = ref(false)
const showControls = ref(true)
const dragging = ref(false)
const played = ref(0)
const duration = ref(0)
const rate = ref(1)
const ended = ref(false)
let suppressUntil = 0
let hideTimer = null

const pipActive = computed(() => state.remoteStream && state.partnerConnected)

function suppressed() {
  return Date.now() < suppressUntil
}

function src(m) {
  return `/api/room/${state.code}/movies/${encodeURIComponent(m.name)}`
}

function fmtSize(n) {
  if (n >= 1024 ** 3) return (n / 1024 ** 3).toFixed(1) + ' GB'
  if (n >= 1024 ** 2) return Math.round(n / 1024 ** 2) + ' MB'
  return Math.round(n / 1024) + ' KB'
}

function fmtTime(t) {
  if (!isFinite(t) || t < 0) t = 0
  const m = Math.floor(t / 60)
  const s = Math.floor(t % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

async function loadMovies() {
  try {
    const r = await fetch(`/api/room/${state.code}/movies`)
    movies.value = (await r.json()).movies || []
  } catch {}
}

function play(m) {
  current.value = m
  ended.value = false
  rate.value = 1
  played.value = 0
  duration.value = 0
  nextTick(() => {
    const v = video.value
    if (!v) return
    v.playbackRate = 1
    v.play().catch(() => {})
  })
}

function back() {
  if (video.value && !video.value.paused) video.value.pause()
  current.value = null
  ended.value = false
  partnerBuffering.value = false
}

function onPlay() {
  if (!suppressed()) sendEvt({ a: 'play', pos: video.value.currentTime, rate: video.value.playbackRate })
}
function onPause() {
  if (!suppressed()) sendEvt({ a: 'pause', pos: video.value.currentTime })
}
function onSeeked() {
  if (!suppressed() && !dragging.value) sendEvt({ a: 'seek', pos: video.value.currentTime })
}
function onRate() {
  rate.value = video.value.playbackRate
  if (!suppressed()) {
    sendEvt({ a: 'rate', rate: video.value.playbackRate, pos: video.value.currentTime, playing: !video.value.paused })
  }
}
function onWaiting() {
  if (!suppressed()) sendEvt({ a: 'buffering', on: true })
}
function onPlaying() {
  if (!suppressed()) sendEvt({ a: 'buffering', on: false, pos: video.value.currentTime })
}
function onEnded() {
  ended.value = true
  if (!suppressed()) sendEvt({ a: 'ended' })
}
function onTime() {
  const v = video.value
  if (!v) return
  played.value = v.currentTime
  if (v.duration && isFinite(v.duration)) duration.value = v.duration
}

function onMovieMsg(m) {
  if (!video.value || !current.value) return
  suppressUntil = Date.now() + 1500
  applyEvt(m, video.value)
  if (m.evt?.a === 'buffering') partnerBuffering.value = !!m.evt.on
  if (m.evt?.a === 'ended') ended.value = true
  if (m.evt?.a === 'play') ended.value = false
}

function togglePlay() {
  const v = video.value
  if (!v) return
  if (v.paused) {
    if (v.currentTime >= (v.duration || 0) - 0.3) v.currentTime = 0
    v.play().catch(() => {})
  } else {
    v.pause()
  }
}

function seekInput(e) {
  dragging.value = true
  const v = video.value
  if (v && duration.value) v.currentTime = Number(e.target.value)
}

function seekDone(e) {
  dragging.value = false
  const v = video.value
  if (!v) return
  v.currentTime = Number(e.target.value)
  sendEvt({ a: 'seek', pos: v.currentTime })
}

function cycleRate() {
  const v = video.value
  if (!v) return
  const i = RATES.indexOf(rate.value)
  v.playbackRate = RATES[(i + 1) % RATES.length]
}

function replay() {
  const v = video.value
  if (!v) return
  v.currentTime = 0
  ended.value = false
  v.play().catch(() => {})
}

async function toggleFs() {
  const el = wrap.value
  if (document.fullscreenElement) {
    await document.exitFullscreen().catch(() => {})
    return
  }
  if (el?.requestFullscreen) await el.requestFullscreen().catch(() => {})
  else if (video.value?.webkitEnterFullscreen) video.value.webkitEnterFullscreen()
}

function poke() {
  showControls.value = true
  clearTimeout(hideTimer)
  hideTimer = setTimeout(() => {
    if (!video.value?.paused) showControls.value = false
  }, 2600)
}

function onPick(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (f) doUpload(f)
}

function onDrop(e) {
  dragOver.value = false
  const f = e.dataTransfer?.files?.[0]
  if (f) doUpload(f)
}

async function doUpload(file) {
  const ext = (file.name.split('.').pop() || '').toLowerCase()
  if (!['mp4', 'm4v', 'webm', 'mkv'].includes(ext)) {
    uploadError.value = 'Use an MP4, M4V, WebM or MKV file.'
    return
  }
  uploadError.value = ''
  uploading.value = true
  pct.value = 0
  try {
    const r = await fetch(`/api/room/${state.code}/uploads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: file.name, size: file.size }),
    })
    if (!r.ok) {
      const d = await r.json().catch(() => ({}))
      throw new Error(d.detail || 'Upload refused')
    }
    const { upload_id, chunk } = await r.json()
    let sent = 0
    let i = 0
    while (sent < file.size) {
      const blob = file.slice(sent, sent + chunk)
      sent += blob.size
      const rr = await fetch(`/api/room/${state.code}/uploads/${upload_id}/${i++}`, {
        method: 'PUT',
        body: blob,
      })
      if (!rr.ok) throw new Error('Upload failed — please try again')
      pct.value = Math.round((sent / file.size) * 100)
    }
    const c = await fetch(`/api/room/${state.code}/uploads/${upload_id}/complete`, { method: 'POST' })
    const done = await c.json().catch(() => ({}))
    if (!c.ok) throw new Error(done.detail || 'Upload failed')
    await loadMovies()
  } catch (e) {
    uploadError.value = e.message
  }
  uploading.value = false
}

async function del(m) {
  await fetch(`/api/room/${state.code}/movies/${encodeURIComponent(m.name)}`, { method: 'DELETE' }).catch(() => {})
  if (current.value?.name === m.name) back()
  await loadMovies()
}

function onMovieAdded() {
  loadMovies()
}
function onMovieRemoved(m) {
  if (current.value?.name === m.name) back()
  loadMovies()
}

onMounted(() => {
  loadMovies()
  on('movie', onMovieMsg)
  on('movie_added', onMovieAdded)
  on('movie_removed', onMovieRemoved)
})

onBeforeUnmount(() => {
  off('movie', onMovieMsg)
  off('movie_added', onMovieAdded)
  off('movie_removed', onMovieRemoved)
  clearTimeout(hideTimer)
})

watch(
  () => pipEl.value,
  (el) => {
    if (el) makeDraggable(el)
  }
)
</script>

<template>
  <div class="view movie scroll-y">
    <div v-if="!current" class="library">
      <div class="head reveal" style="--d: 0ms">
        <h1>Movie night</h1>
        <p class="sub">Upload a movie — you each get your own stream, kept in sync. MP4 (H.264) works best.</p>
      </div>

      <label
        class="card drop reveal"
        style="--d: 60ms"
        :class="{ over: dragOver, busy: uploading }"
        @dragover.prevent="dragOver = true"
        @dragleave="dragOver = false"
        @drop.prevent="onDrop"
      >
        <SvgIcon v-if="!uploading" name="upload" :size="28" />
        <SvgIcon v-else name="loader" :size="28" class="spin" />
        <span v-if="!uploading">Drop a video here or <b>browse files</b></span>
        <div v-else class="prog">
          <div class="prog-bar" :style="{ width: pct + '%' }"></div>
          <span>{{ pct }}%</span>
        </div>
        <input ref="fileEl" type="file" accept=".mp4,.m4v,.webm,.mkv" hidden @change="onPick" />
      </label>
      <p v-if="uploadError" class="err reveal" style="--d: 90ms">{{ uploadError }}</p>

      <div v-if="movies.length" class="grid">
        <div
          v-for="(m, i) in movies"
          :key="m.name"
          class="card mcard reveal"
          :style="{ '--d': 100 + i * 45 + 'ms' }"
        >
          <span class="mthumb"><SvgIcon name="film" :size="26" /></span>
          <div class="mmeta">
            <b :title="m.name">{{ m.name }}</b>
            <span>{{ fmtSize(m.size) }}</span>
          </div>
          <div class="mactions">
            <button class="btn sm primary" @click="play(m)">
              <SvgIcon name="play" :size="15" />
              Play
            </button>
            <button class="btn sm ghost danger" title="Delete" @click="del(m)">
              <SvgIcon name="trash" :size="15" />
            </button>
          </div>
        </div>
      </div>

      <div v-else class="empty reveal" style="--d: 140ms">
        <SvgIcon name="film" :size="30" />
        <p class="sub">No movies yet. Drop one above and it appears for both of you instantly.</p>
      </div>
    </div>

    <div v-else ref="wrap" class="player" @mousemove="poke" @touchstart="poke">
      <video
        ref="video"
        class="movie-video"
        :src="src(current)"
        playsinline
        preload="auto"
        @play="onPlay"
        @pause="onPause"
        @seeked="onSeeked"
        @ratechange="onRate"
        @waiting="onWaiting"
        @playing="onPlaying"
        @ended="onEnded"
        @timeupdate="onTime"
        @click="togglePlay"
      ></video>

      <div v-if="pipActive" ref="pipEl" class="pip">
        <video :srcObject="state.remoteStream" autoplay playsinline class="pip-video" :muted="state.tab !== 'movie'" />
        <span class="pip-name">{{ state.partner?.name }}</span>
      </div>

      <div v-if="partnerBuffering" class="buff-badge">
        <SvgIcon name="loader" :size="15" class="spin" />
        {{ state.partner?.name }} is buffering — paused to stay in sync
      </div>

      <div v-if="ended" class="ended">
        <h2>The end</h2>
        <div class="ended-actions">
          <button class="btn primary" @click="replay">
            <SvgIcon name="refresh" :size="17" />
            Watch again
          </button>
          <button class="btn ghost" @click="back">Back to library</button>
        </div>
      </div>

      <button class="back-btn icon-btn" title="Back to library" @click.stop="back">
        <SvgIcon name="arrow" :size="19" />
      </button>

      <div class="ctrlbar" :class="{ hidden: !showControls && !video?.paused }">
        <input
          class="seek"
          type="range"
          min="0"
          :max="Math.max(duration, 0.01)"
          step="0.05"
          :value="Math.min(played, duration)"
          @input="seekInput"
          @change="seekDone"
        />
        <div class="ctrlrow">
          <button class="icon-btn dark" @click="togglePlay">
            <SvgIcon :name="video?.paused ? 'play' : 'pause'" :size="20" />
          </button>
          <span class="time">{{ fmtTime(played) }} / {{ fmtTime(duration) }}</span>
          <button class="pill rate-pill" @click="cycleRate">{{ rate }}x</button>
          <button class="icon-btn dark" @click="toggleFs">
            <SvgIcon name="fullscreen" :size="19" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.movie { padding: 22px; }
.library { max-width: 760px; margin: 0 auto; display: flex; flex-direction: column; gap: 18px; }

.head { display: flex; flex-direction: column; gap: 4px; }

.drop {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 30px 20px;
  border: 2px dashed var(--border);
  cursor: pointer;
  color: var(--muted);
  font-size: 15px;
  transition: border-color 0.15s ease, background 0.15s ease;
  text-align: center;
}
.drop:hover, .drop.over { border-color: var(--acc); background: var(--acc-soft); color: var(--acc-dark); }
.drop.busy { pointer-events: none; }
.drop b { color: var(--acc-dark); }

.prog { display: flex; align-items: center; gap: 10px; width: 100%; max-width: 320px; }
.prog-bar { height: 8px; background: var(--acc); border-radius: 6px; transition: width 0.2s ease; }
.prog span { font-weight: 700; font-size: 13px; color: var(--acc-dark); min-width: 38px; }

.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.mcard { display: flex; align-items: center; gap: 12px; padding: 12px 14px; }
.mthumb {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: var(--acc-soft);
  color: var(--acc-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.mmeta { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.mmeta b {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 14px;
}
.mmeta span { color: var(--muted); font-size: 12.5px; }
.mactions { display: flex; gap: 8px; }

.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  padding: 30px;
  text-align: center;
}

.player {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 320px;
  background: #0c1412;
  border-radius: var(--r);
  overflow: hidden;
}
.movie-video { width: 100%; height: 100%; object-fit: contain; display: block; }

.pip {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 180px;
  aspect-ratio: 4 / 3;
  border-radius: 12px;
  overflow: hidden;
  border: 2px solid rgba(255, 255, 255, 0.85);
  box-shadow: var(--shadow);
  z-index: 30;
  background: #1a2522;
}
.pip-video { width: 100%; height: 100%; object-fit: cover; display: block; }
.pip-name {
  position: absolute;
  left: 6px;
  bottom: 6px;
  padding: 2px 9px;
  border-radius: 999px;
  background: rgba(12, 20, 18, 0.65);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.buff-badge {
  position: absolute;
  left: 14px;
  bottom: 84px;
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(12, 20, 18, 0.8);
  color: #fff;
  font-size: 12.5px;
  font-weight: 600;
  padding: 8px 14px;
  border-radius: 999px;
  z-index: 25;
}

.ended {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  background: rgba(12, 20, 18, 0.88);
  z-index: 40;
  color: #fff;
}
.ended-actions { display: flex; gap: 10px; }

.back-btn { position: absolute; top: 14px; left: 14px; z-index: 30; }
.back-btn .ic { transform: scaleX(-1); }

.ctrlbar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 34px 16px 14px;
  background: linear-gradient(transparent, rgba(12, 20, 18, 0.85));
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: opacity 0.25s ease, transform 0.25s ease;
  z-index: 20;
}
.ctrlbar.hidden { opacity: 0; transform: translateY(10px); pointer-events: none; }

.seek {
  width: 100%;
  accent-color: var(--acc);
  height: 18px;
  cursor: pointer;
}
.ctrlrow { display: flex; align-items: center; gap: 12px; }
.icon-btn.dark {
  background: rgba(255, 255, 255, 0.14);
  border-color: transparent;
  color: #fff;
}
.time { color: #fff; font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; }
.rate-pill {
  cursor: pointer;
  background: rgba(255, 255, 255, 0.14);
  border-color: transparent;
  color: #fff;
  padding: 7px 12px;
}
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 720px) {
  .movie { padding: 14px; }
  .grid { grid-template-columns: 1fr; }
  .player { border-radius: 12px; }
  .pip { width: 116px; top: 10px; right: 10px; }
  .buff-badge { bottom: 74px; left: 10px; right: 10px; justify-content: center; }
}
</style>
