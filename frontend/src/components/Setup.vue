<script setup>
import { ref, onMounted } from 'vue'
import { state, createRoom, getSavedRoom, joinRoom } from '../store.js'
import SvgIcon from '../icons.js'

const step = ref(0)
const name = ref('')
const code = ref('')
const busy = ref(false)
const error = ref('')
const inviteLink = ref(false)
const savedRoom = ref(null)

onMounted(() => {
  savedRoom.value = getSavedRoom()
  if (savedRoom.value) name.value = savedRoom.value.name
  const p = new URLSearchParams(location.search).get('r')
  if (p) {
    code.value = p.toUpperCase()
    inviteLink.value = true
  }
})

async function resumeSavedRoom() {
  if (!savedRoom.value) return
  busy.value = true
  error.value = ''
  try {
    await joinRoom(savedRoom.value.code, savedRoom.value.name)
    state.view = 'room'
    state.tab = 'call'
  } catch (e) {
    error.value = e.message || 'Could not reconnect to that room'
  }
  busy.value = false
}

function next() {
  if (!name.value.trim()) return
  error.value = ''
  step.value = inviteLink.value ? 2 : 1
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
        <span class="private-tag"><span class="dot"></span> A SPACE FOR TWO</span>
      </div>

      <Transition name="fade" mode="out-in">
        <div v-if="step === 0" :key="0" class="panel setup-card">
          <p class="eyebrow reveal" style="--d: 50ms">YOUR PRIVATE HANGOUT</p>
          <h1 class="reveal" style="--d: 90ms">Good nights are<br />better <span>together.</span></h1>
          <p class="sub intro reveal" style="--d: 130ms">
            Video calls, shared videos and friendly competition. Just the two of you.
          </p>
          <div class="features reveal" style="--d: 170ms" aria-label="What you can do together">
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="video" :size="18" /></span>
              <span>Video call</span>
            </div>
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="play" :size="18" /></span>
              <span>Watch together</span>
            </div>
            <div class="feature">
              <span class="feature-icon"><SvgIcon name="gamepad" :size="18" /></span>
              <span>Play games</span>
            </div>
          </div>
          <label class="field-label reveal" style="--d: 210ms" for="display-name">What should we call you?</label>
          <div class="reveal" style="--d: 230ms">
            <input
              id="display-name"
              v-model="name"
              class="input"
              placeholder="Enter your name"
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
          <button
            v-if="savedRoom && !inviteLink"
            class="btn ghost wide reveal"
            style="--d: 300ms"
            :disabled="busy"
            @click="resumeSavedRoom"
          >
            Rejoin {{ savedRoom.code }}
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
          <p class="sub reveal" style="--d: 40ms">
            {{ inviteLink ? 'Your room code is ready. Confirm it to join.' : 'Type the 6-letter code your partner shared.' }}
          </p>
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
          <button class="btn ghost wide reveal" style="--d: 170ms" @click="step = inviteLink ? 0 : 1">Back</button>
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
    radial-gradient(ellipse at 50% 0%, rgba(184, 243, 107, 0.1), transparent 49%),
    radial-gradient(ellipse at 4% 100%, rgba(115, 92, 255, 0.08), transparent 34%),
    #0a0c10;
  overflow-y: auto;
}

.glow {
  position: absolute;
  z-index: -1;
  width: 280px;
  height: 280px;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.17;
  pointer-events: none;
}
.glow-top { top: 8%; left: 8%; background: #b8f36b; }
.glow-bottom { right: 6%; bottom: 4%; background: #8174ff; }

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
.logo { width: 36px; height: 36px; border-radius: 11px; box-shadow: 0 0 28px rgba(184, 243, 107, 0.1); }
.private-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: 5px;
  padding: 6px 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: rgba(18, 22, 30, 0.8);
  color: var(--muted);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.private-tag .dot, .foot .dot { width: 6px; height: 6px; color: var(--acc-dark); }

.panel { width: 100%; display: flex; flex-direction: column; gap: 14px; align-items: stretch; }
.setup-card {
  padding: 34px;
  border: 1px solid #292f39;
  border-radius: 24px;
  background: rgba(18, 22, 30, 0.91);
  box-shadow: 0 28px 90px rgba(0, 0, 0, 0.38), inset 0 1px rgba(255, 255, 255, 0.025);
  backdrop-filter: blur(16px);
}
.panel h1 { margin-bottom: 0; font-size: clamp(30px, 7vw, 39px); line-height: 1.1; letter-spacing: -0.05em; }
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
  border: 1px solid #252b35;
  border-radius: 14px;
  background: #171b24;
  color: #c7ccd4;
  font-size: 11px;
  font-weight: 600;
}
.feature-icon {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 11px;
  background: rgba(184, 243, 107, 0.12);
  color: var(--acc);
}
.field-label {
  margin-top: 2px;
  color: #d4d8de;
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
  background: rgba(184, 243, 107, 0.12);
  color: var(--acc);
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
.foot i { width: 3px; height: 3px; border-radius: 50%; background: #626b78; }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 480px) {
  .setup { padding-left: 16px; padding-right: 16px; }
  .brand { margin-bottom: 18px; }
  .setup-card { padding: 26px 20px; border-radius: 20px; }
  .foot { flex-wrap: wrap; justify-content: center; gap: 7px; font-size: 10.5px; }
}
</style>
