<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { state, on, off } from '../store.js'
import webrtc from '../webrtc.js'
import SvgIcon from '../icons.js'
import { makeDraggable } from '../drag.js'

const localEl = ref(null)
const remoteEl = ref(null)
const pipEl = ref(null)
const camOn = ref(true)
const micOn = ref(true)
const quality = ref(1.5)
const camError = ref('')
const copied = ref(false)
const started = ref(false)

const rtcLabel = computed(() => {
  return (
    {
      connecting: 'Connecting',
      connected: 'Connected',
      disconnected: 'Reconnecting',
      failed: 'Connection lost',
    }[state.rtcState] || 'Starting'
  )
})

async function init() {
  if (!localEl.value || !remoteEl.value) return
  const r = await webrtc.start(localEl.value, remoteEl.value)
  started.value = true
  if (!r.ok) {
    camError.value =
      r.reason === 'denied'
        ? 'Camera or mic was blocked in your browser. Allow them and rejoin, or use text chat.'
        : 'This browser does not support video calls.'
  } else {
    webrtc.setBitrate(quality.value)
  }
}

function restartIfUp() {
  if (started.value && localEl.value && remoteEl.value) {
    webrtc.restart(localEl.value, remoteEl.value)
    webrtc.setBitrate(quality.value)
  }
}

function onPartnerJoin() {
  if (!started.value) return
  camError.value = ''
  restartIfUp()
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(`${location.origin}?r=${state.code}`)
    copied.value = true
    setTimeout(() => (copied.value = false), 1800)
  } catch {}
}

function changeQuality() {
  webrtc.setBitrate(Number(quality.value))
}

onMounted(async () => {
  await nextTick()
  init()
  on('partner_join', onPartnerJoin)
  on('joined', () => {
    if (started.value) restartIfUp()
  })
  nextTick(() => pipEl.value && makeDraggable(pipEl.value))
})

onBeforeUnmount(() => {
  off('partner_join', onPartnerJoin)
  webrtc.stop()
})
</script>

<template>
  <div class="view call">
    <div class="stage">
      <video ref="remoteEl" autoplay playsinline class="big" :muted="state.tab !== 'call'" />

      <span v-if="state.partnerConnected && state.remoteStream" class="name-tag remote-tag">
        {{ state.partner?.name }}
      </span>

      <div v-if="!state.partnerConnected" class="waiting">
        <div class="wait-card card reveal">
          <SvgIcon name="sparkles" :size="30" class="spark-ic" />
          <h2>Waiting for your partner</h2>
          <p class="sub">Send them this room code or link</p>
          <button class="pill big-code" @click="copyCode">
            <b>{{ state.code }}</b>
            <SvgIcon :name="copied ? 'check' : 'copy'" :size="17" />
          </button>
          <p v-if="camError" class="err">{{ camError }}</p>
        </div>
      </div>

      <div v-else-if="!state.remoteStream" class="connecting">
        <SvgIcon name="loader" :size="26" class="spin" />
        <span>{{ rtcLabel }}…</span>
      </div>

      <div ref="pipEl" class="pip">
        <video ref="localEl" autoplay playsinline muted class="pip-video" />
        <span class="name-tag">You</span>
      </div>

      <div v-if="camError && state.partnerConnected" class="cam-warn">{{ camError }}</div>

      <div class="controls">
        <button
          class="icon-btn"
          :class="micOn ? 'on' : 'off'"
          :title="micOn ? 'Mute mic' : 'Unmute mic'"
          @click="micOn = !micOn; webrtc.toggleMic(micOn)"
        >
          <SvgIcon :name="micOn ? 'mic' : 'mic-off'" :size="20" />
        </button>
        <button
          class="icon-btn"
          :class="camOn ? 'on' : 'off'"
          :title="camOn ? 'Turn camera off' : 'Turn camera on'"
          @click="camOn = !camOn; webrtc.toggleCam(camOn)"
        >
          <SvgIcon :name="camOn ? 'video' : 'video-off'" :size="20" />
        </button>
        <label class="quality" title="Video quality — lower it if the call stutters">
          <SvgIcon name="wifi" :size="17" />
          <select v-model="quality" @change="changeQuality">
            <option :value="0.8">Data saver</option>
            <option :value="1.5">Balanced</option>
            <option :value="3">HD</option>
          </select>
        </label>
        <span class="badge gray" v-if="state.partnerConnected">{{ rtcLabel }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.call { display: flex; background: #0c1412; }
.stage {
  position: relative;
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.big {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  background: #0c1412;
}

.name-tag {
  position: absolute;
  left: 12px;
  bottom: 12px;
  padding: 4px 12px;
  border-radius: 999px;
  background: rgba(12, 20, 18, 0.65);
  color: #fff;
  font-size: 12.5px;
  font-weight: 600;
  z-index: 5;
}
.remote-tag { left: auto; right: 12px; }

.waiting {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg);
  z-index: 10;
  padding: 20px;
}
.wait-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 34px 30px;
  text-align: center;
  max-width: 340px;
}
.spark-ic { color: var(--acc); margin-bottom: 4px; }
.big-code { font-size: 20px; letter-spacing: 0.12em; cursor: pointer; padding: 12px 22px; }

.connecting {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #fff;
  font-weight: 600;
  font-size: 14px;
  z-index: 8;
}

.pip {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 178px;
  aspect-ratio: 4 / 3;
  border-radius: 14px;
  overflow: hidden;
  border: 2px solid rgba(255, 255, 255, 0.85);
  box-shadow: var(--shadow);
  z-index: 15;
  background: #1a2522;
}
.pip-video { width: 100%; height: 100%; object-fit: cover; display: block; }

.cam-warn {
  position: absolute;
  top: 16px;
  left: 16px;
  max-width: 300px;
  background: #fee2e2;
  color: #b91c1c;
  font-size: 13px;
  font-weight: 500;
  padding: 10px 14px;
  border-radius: 12px;
  z-index: 14;
}

.controls {
  position: absolute;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  backdrop-filter: blur(14px);
  z-index: 20;
}

.quality {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.9);
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
}
.quality select {
  border: none;
  background: none;
  outline: none;
  font: inherit;
  cursor: pointer;
  color: var(--ink);
}

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 720px) {
  .pip { width: 118px; top: 10px; right: 10px; }
  .controls { bottom: calc(14px + var(--safe-b)); gap: 8px; }
}
</style>
