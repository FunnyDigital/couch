<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { state, on, off, send } from '../../store.js'
import SvgIcon from '../../icons.js'

const W = 480
const H = 320
const PAD = 14
const PW = 9
const PH = 64
const R = 6
const BASE = 240
const WIN = 5

const canvas = ref(null)
const isHost = computed(() => state.me?.creator)
const g = reactive({
  bx: W / 2, by: H / 2, vx: 0, vy: 0,
  left: 0.5, right: 0.5, sl: 0, sr: 0,
  serve: true, over: false, launch: 0,
})

let raf = 0
let lastT = 0
let sendT = 0
let lastInputSent = 0
const keys = { up: false, down: false }
const myY = ref(0.5)
let ctx = null

const status = computed(() => {
  if (!state.partnerConnected) return 'Waiting for your partner…'
  if (g.over) {
    const meWon = (isHost.value && g.sl >= WIN) || (!isHost.value && g.sr >= WIN)
    return meWon ? 'You win!' : `${state.partner?.name} wins`
  }
  if (g.serve) return 'Get ready…'
  return ''
})

function applyReset() {
  g.bx = W / 2
  g.by = H / 2
  g.vx = 0
  g.vy = 0
  g.left = 0.5
  g.right = 0.5
  g.serve = true
  g.over = false
  g.launch = performance.now() + 1200
}

function doReset() {
  send({ type: 'game', game: 'pong', evt: { a: 'reset' } })
  if (isHost.value) applyReset()
}

function launch() {
  const dir = Math.random() < 0.5 ? 1 : -1
  g.vx = dir * BASE
  g.vy = (Math.random() * 0.7 - 0.35) * BASE
  g.serve = false
}

function step(dt) {
  if (g.over || g.serve || !state.partnerConnected) return
  g.bx += g.vx * dt
  g.by += g.vy * dt
  if (g.by < R) { g.by = R; g.vy = Math.abs(g.vy) }
  if (g.by > H - R) { g.by = H - R; g.vy = -Math.abs(g.vy) }
  const ly = g.left * H
  const ry = g.right * H
  if (g.vx < 0 && g.bx - R <= PAD + PW && g.bx - R >= PAD - 2 && g.by >= ly - PH / 2 && g.by <= ly + PH / 2) {
    g.bx = PAD + PW + R
    hit(ly)
  }
  if (g.vx > 0 && g.bx + R >= W - PAD - PW && g.bx + R <= W - PAD + 2 && g.by >= ry - PH / 2 && g.by <= ry + PH / 2) {
    g.bx = W - PAD - PW - R
    hit(ry)
  }
  if (g.bx < -24) { g.sr++; serveNext() }
  if (g.bx > W + 24) { g.sl++; serveNext() }
  if (g.sl >= WIN || g.sr >= WIN) {
    g.over = true
    send({ type: 'game', game: 'pong', evt: { a: 'over' } })
  }
}

function hit(paddleY) {
  g.vx = -g.vx * 1.07
  const cap = BASE * 1.9
  g.vx = Math.max(-cap, Math.min(cap, g.vx))
  g.vy += ((g.by - paddleY) / (PH / 2)) * 0.4 * Math.abs(g.vx)
  g.vy = Math.max(-cap, Math.min(cap, g.vy))
}

function serveNext() {
  g.bx = W / 2
  g.by = H / 2
  g.vx = 0
  g.vy = 0
  g.serve = true
  g.launch = performance.now() + 1400
}

function clamp(y) {
  return Math.max(0.06, Math.min(0.94, y))
}

function loop(t) {
  const dt = Math.min(0.05, lastT ? (t - lastT) / 1000 : 0.016)
  lastT = t
  if (isHost.value) {
    if (keys.up) myY.value = clamp(myY.value - dt * 1.5)
    if (keys.down) myY.value = clamp(myY.value + dt * 1.5)
    g.left = myY.value
    if (g.serve && !g.over && state.partnerConnected && t >= g.launch) launch()
    step(dt)
    if (t - sendT > 33) {
      sendT = t
      send({
        type: 'game', game: 'pong',
        evt: { a: 'state', bx: g.bx, by: g.by, left: g.left, right: g.right, sl: g.sl, sr: g.sr, serve: g.serve, over: g.over },
      })
    }
  } else {
    if (t - lastInputSent > 40) {
      lastInputSent = t
      send({ type: 'game', game: 'pong', evt: { a: 'paddle', y: myY.value } })
    }
  }
  draw()
  raf = requestAnimationFrame(loop)
}

function draw() {
  if (!ctx) return
  ctx.fillStyle = '#0c1412'
  ctx.fillRect(0, 0, W, H)
  ctx.strokeStyle = 'rgba(255,255,255,0.12)'
  ctx.setLineDash([8, 10])
  ctx.beginPath()
  ctx.moveTo(W / 2, 8)
  ctx.lineTo(W / 2, H - 8)
  ctx.stroke()
  ctx.setLineDash([])

  ctx.fillStyle = '#10b981'
  roundRect(PAD, g.left * H - PH / 2, PW, PH, 5)
  ctx.fill()
  ctx.fillStyle = '#f8fafc'
  roundRect(W - PAD - PW, g.right * H - PH / 2, PW, PH, 5)
  ctx.fill()

  ctx.fillStyle = '#ffffff'
  ctx.beginPath()
  ctx.arc(g.bx, g.by, R, 0, Math.PI * 2)
  ctx.fill()

  ctx.font = '700 26px -apple-system, Segoe UI, sans-serif'
  ctx.textAlign = 'center'
  ctx.fillStyle = 'rgba(255,255,255,0.85)'
  ctx.fillText(String(g.sl), W / 2 - 44, 36)
  ctx.fillText(String(g.sr), W / 2 + 44, 36)

  if (g.serve && !g.over && state.partnerConnected) {
    ctx.font = '600 14px -apple-system, Segoe UI, sans-serif'
    ctx.fillStyle = 'rgba(255,255,255,0.6)'
    ctx.fillText('Get ready…', W / 2, H / 2 - 26)
  }
}

function roundRect(x, y, w, h, r) {
  ctx.beginPath()
  ctx.roundRect(x, y, w, h, r)
}

function setInput(e) {
  const rect = canvas.value.getBoundingClientRect()
  myY.value = clamp((e.clientY - rect.top) / rect.height)
}

function onGame(m) {
  if (m.game !== 'pong') return
  const e = m.evt
  if (e.a === 'state' && !isHost.value) {
    g.bx = e.bx; g.by = e.by
    g.left = e.left; g.right = e.right
    g.sl = e.sl; g.sr = e.sr
    g.serve = e.serve; g.over = e.over
  }
  if (e.a === 'paddle' && isHost.value) g.right = clamp(e.y)
  if (e.a === 'reset') applyReset()
  if (e.a === 'over') g.over = true
}

function keyDown(e) {
  if (e.code === 'ArrowUp' || e.code === 'KeyW') keys.up = true
  if (e.code === 'ArrowDown' || e.code === 'KeyS') keys.down = true
}
function keyUp(e) {
  if (e.code === 'ArrowUp' || e.code === 'KeyW') keys.up = false
  if (e.code === 'ArrowDown' || e.code === 'KeyS') keys.down = false
}

function sizeCanvas() {
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  canvas.value.width = W * dpr
  canvas.value.height = H * dpr
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
}

onMounted(() => {
  ctx = canvas.value.getContext('2d')
  sizeCanvas()
  window.addEventListener('resize', sizeCanvas)
  window.addEventListener('keydown', keyDown)
  window.addEventListener('keyup', keyUp)
  on('game', onGame)
  applyReset()
  raf = requestAnimationFrame(loop)
})

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('resize', sizeCanvas)
  window.removeEventListener('keydown', keyDown)
  window.removeEventListener('keyup', keyUp)
  off('game', onGame)
})
</script>

<template>
  <div class="pong">
    <div class="statusbar">
      <span class="score-pill">
        <b>{{ g.sl }}</b>
        <span class="vs">You</span>
      </span>
      <span v-if="status" class="badge" :class="{ gray: status.startsWith('Waiting'), warn: status === 'Get ready…' }">
        {{ status }}
      </span>
      <span class="score-pill">
        <span class="vs">{{ state.partner?.name }}</span>
        <b>{{ g.sr }}</b>
      </span>
    </div>

    <div class="field">
      <canvas
        ref="canvas"
        class="cvs"
        @pointermove="setInput"
        @pointerdown="setInput"
      ></canvas>
      <div v-if="g.over" class="overlay">
        <h2>{{ (isHost && g.sl >= WIN) || (!isHost && g.sr >= WIN) ? 'You win!' : state.partner?.name + ' wins' }}</h2>
        <button class="btn primary" @click="doReset">
          <SvgIcon name="refresh" :size="17" />
          Play again
        </button>
      </div>
    </div>

    <p class="hint sub">Move your mouse or finger over the field · arrow keys work too</p>
  </div>
</template>

<style scoped>
.pong { display: flex; flex-direction: column; gap: 14px; align-items: center; }

.statusbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  max-width: 560px;
}

.score-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 6px 14px;
}
.score-pill b { font-size: 18px; color: var(--acc-dark); }
.vs { font-size: 12.5px; font-weight: 600; color: var(--muted); }

.field {
  position: relative;
  width: 100%;
  max-width: 560px;
  aspect-ratio: 3 / 2;
  border-radius: 18px;
  overflow: hidden;
  box-shadow: var(--shadow);
  border: 1.5px solid var(--border);
  touch-action: none;
}
.cvs { width: 100%; height: 100%; display: block; cursor: crosshair; }

.overlay {
  position: absolute;
  inset: 0;
  background: rgba(12, 20, 18, 0.82);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #fff;
}

.hint { text-align: center; }
</style>
