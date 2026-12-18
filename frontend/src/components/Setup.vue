<script setup>
import { ref, onMounted } from 'vue'
import { state, createRoom, joinRoom } from '../store.js'
import SvgIcon from '../icons.js'

const step = ref(0)
const name = ref('')
const code = ref('')
const busy = ref(false)
const error = ref('')

onMounted(() => {
  const p = new URLSearchParams(location.search).get('r')
  if (p) {
    code.value = p.toUpperCase()
    step.value = 2
  }
})

function next() {
  if (!name.value.trim()) return
  error.value = ''
  step.value = 1
}

async function doCreate() {
  busy.value = true
  error.value = ''
  try {
    await createRoom(name.value.trim())
    state.view = 'room'
    state.tab = 'call'
  } catch (e) {
    error.value = e.message || 'Could not create room'
  }
  busy.value = false
}

function chooseJoin() {
  error.value = ''
  step.value = 2
}

async function doJoin() {
  const c = code.value.trim().toUpperCase()
  if (!/^[A-Z2-9]{6}$/.test(c)) {
    error.value = 'Room codes are 6 letters and numbers'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await joinRoom(c, name.value.trim())
    state.view = 'room'
    state.tab = 'call'
  } catch (e) {
    error.value = e.message || 'Could not join that room'
  }
  busy.value = false
}
</script>

<template>
  <div class="setup">
    <div class="glow glow-top" aria-hidden="true"></div>
    <div class="glow glow-bottom" aria-hidden="true"></div>
    <div class="wrap">
      <div class="brand reveal" style="--d: 0ms">
        <img src="/icon.svg" alt="" class="logo" />
        <span>Couch</span>
        <span class="private-tag"><span class="dot"></span> YOUR PRIVATE ROOM</span>
      </div>

      <Transition name="fade" mode="out-in">
        <div v-if="step === 0" :key="0" class="panel setup-card">
          <p class="eyebrow reveal" style="--d: 50ms">A little closer, wherever you are</p>
          <h1 class="reveal" style="--d: 90ms">Make time for <span>together.</span></h1>
          <p class="sub intro reveal" style="--d: 130ms">
            Your own cozy corner to watch, talk and play. Just the two of you.
          </p>
          <div class="features reveal" style="--d: 170ms" aria-label="What you can do together">
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="video" :size="18" /></span>
              <span>Video call</span>
            </div>
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="film" :size="18" /></span>
              <span>Movie night</span>
            </div>
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="gamepad" :size="18" /></span>
              <span>Play games</span>
            </div>
          </div>
          <label class="field-label reveal" style="--d: 210ms" for="display-name">First, what should we call you?</label>
          <div class="reveal" style="--d: 230ms">
            <input
              id="display-name"
              v-model="name"
              class="input"
              placeholder="Your name"
              maxlength="24"
              autocomplete="nickname"
              autofocus
              @keydown.enter="next"
            />
          </div>
          <button class="btn primary wide reveal" style="--d: 270ms" :disabled="!name.trim()" @click="next">
            Continue
            <SvgIcon name="arrow" :size="17" />
          </button>
        </div>

        <div v-else-if="step === 1" :key="1" class="panel setup-card">
          <h1 class="reveal" style="--d: 0ms">Hi {{ name.trim() }}</h1>
          <p class="sub reveal" style="--d: 40ms">Start a room for the two of you, or join one.</p>
          <button class="card option reveal" style="--d: 80ms" :disabled="busy" @click="doCreate">
            <span class="opt-icon"><SvgIcon name="sparkles" :size="22" /></span>
            <span class="opt-text">
              <b>Create a room</b>
              <small>Get a 6-letter code to share</small>
            </span>
            <SvgIcon name="arrow" :size="18" class="opt-arrow" />
          </button>
          <button class="card option reveal" style="--d: 130ms" @click="chooseJoin">
            <span class="opt-icon"><SvgIcon name="link" :size="22" /></span>
            <span class="opt-text">
              <b>Join a room</b>
              <small>Enter the code you were given</small>
            </span>
            <SvgIcon name="arrow" :size="18" class="opt-arrow" />
          </button>
          <button class="btn ghost wide reveal" style="--d: 180ms" @click="step = 0">Back</button>
        </div>

        <div v-else :key="2" class="panel setup-card">
          <h1 class="reveal" style="--d: 0ms">Join a room</h1>
          <p class="sub reveal" style="--d: 40ms">Type the 6-letter code your partner shared.</p>
          <div class="reveal" style="--d: 80ms">
            <input
              v-model="code"
              class="input code-input"
              placeholder="ABCDEF"
              maxlength="6"
              autocomplete="off"
              spellcheck="false"
              aria-label="Six-letter room code"
              autofocus
              @keydown.enter="doJoin"
              @input="code = code.toUpperCase().replace(/[^A-Z2-9]/g, '')"
            />
          </div>
          <button class="btn primary wide reveal" style="--d: 130ms" :disabled="busy || code.length !== 6" @click="doJoin">
            <SvgIcon v-if="busy" name="loader" :size="17" class="spin" />
            Join room
          </button>
          <button class="btn ghost wide reveal" style="--d: 170ms" @click="step = 1">Back</button>
        </div>
      </Transition>

      <p v-if="error" class="err reveal" style="--d: 220ms" role="alert">{{ error }}</p>
      <p class="foot"><span class="dot"></span> One room code <i></i> Two people <i></i> No account needed</p>
    </div>
  </div>
</template>

<style scoped>
.setup {
  position: relative;
  isolation: isolate;
  height: 100%;
  height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: calc(32px + var(--safe-t)) 20px calc(32px + var(--safe-b));
  background:
    radial-gradient(ellipse at 50% 0%, rgba(209, 250, 229, 0.62), transparent 52%),
    #f6f8f7;
  overflow-y: auto;
}

.glow {
  position: absolute;
  z-index: -1;
  width: 280px;
  height: 280px;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.24;
  pointer-events: none;
}
.glow-top { top: 8%; left: 8%; background: #6ee7b7; }
.glow-bottom { right: 6%; bottom: 4%; background: #a7f3d0; }

.wrap {
  width: 100%;
  max-width: 448px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.brand {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 24px;
  font-size: 19px;
  font-weight: 800;
  letter-spacing: -0.04em;
}
.logo { width: 34px; height: 34px; border-radius: 10px; box-shadow: var(--shadow-sm); }
.private-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: 5px;
  padding: 6px 9px;
  border: 1px solid rgba(15, 26, 23, 0.08);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--muted);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.private-tag .dot, .foot .dot { width: 6px; height: 6px; color: var(--acc-dark); }

.panel { width: 100%; display: flex; flex-direction: column; gap: 14px; align-items: stretch; }
.setup-card {
  padding: 34px;
  border: 1px solid rgba(15, 26, 23, 0.08);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.88);
  box-shadow: 0 24px 70px rgba(15, 26, 23, 0.09), 0 2px 8px rgba(15, 26, 23, 0.03);
  backdrop-filter: blur(16px);
}
.panel h1 { margin-bottom: 0; font-size: clamp(29px, 7vw, 37px); line-height: 1.12; letter-spacing: -0.045em; }
.panel h1 span { color: var(--acc-dark); }
.eyebrow {
  color: var(--acc-dark);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.intro { max-width: 310px; margin: 0 auto 2px; }
.features {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin: 2px 0 6px;
}
.feature {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  padding: 12px 4px 10px;
  border: 1px solid #edf1ef;
  border-radius: 14px;
  background: #fbfcfb;
  color: #43504b;
  font-size: 11px;
  font-weight: 600;
}
.feature-icon {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 11px;
  background: var(--acc-soft);
  color: var(--acc-dark);
}
.field-label {
  margin-top: 2px;
  color: #394640;
  font-size: 13px;
  font-weight: 650;
  text-align: left;
}
.setup-card .input { padding: 13px 15px; }
.setup-card .btn.primary { min-height: 48px; margin-top: 2px; }
.setup-card .sub { margin-bottom: 2px; }

.option {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
  text-align: left;
  transition: transform 0.15s ease, border-color 0.15s ease;
}
.option:hover { border-color: var(--acc); transform: translateY(-2px); }
.option:disabled { opacity: 0.5; pointer-events: none; }

.opt-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: var(--acc-soft);
  color: var(--acc-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.opt-text { display: flex; flex-direction: column; flex: 1; }
.opt-text b { font-size: 15.5px; }
.opt-text small { color: var(--muted); font-size: 13px; }
.opt-arrow { color: var(--muted); }

.wide { width: 100%; }
.code-input {
  text-align: center;
  letter-spacing: 0.35em;
  font-size: 22px;
  font-weight: 700;
  text-transform: uppercase;
}
.foot {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-top: 20px;
  color: var(--muted);
  font-size: 11.5px;
}
.foot i { width: 3px; height: 3px; border-radius: 50%; background: #a7b2ac; }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 480px) {
  .setup { padding-left: 16px; padding-right: 16px; }
  .brand { margin-bottom: 18px; }
  .setup-card { padding: 26px 20px; border-radius: 20px; }
  .foot { flex-wrap: wrap; justify-content: center; gap: 7px; font-size: 10.5px; }
}
</style>
