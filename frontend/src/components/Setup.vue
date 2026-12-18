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
    <div class="wrap">
      <img src="/icon.svg" alt="Couch" class="logo reveal" style="--d: 0ms" />

      <Transition name="fade" mode="out-in">
        <div v-if="step === 0" :key="0" class="panel">
          <h1 class="reveal" style="--d: 60ms">Welcome to Couch</h1>
          <p class="sub reveal" style="--d: 110ms">
            Watch movies, video call and play games together — no accounts, no ads, just your own room.
          </p>
          <div class="reveal" style="--d: 160ms">
            <input
              v-model="name"
              class="input"
              placeholder="What should we call you?"
              maxlength="24"
              autofocus
              @keydown.enter="next"
            />
          </div>
          <button class="btn primary wide reveal" style="--d: 210ms" :disabled="!name.trim()" @click="next">
            Continue
            <SvgIcon name="arrow" :size="17" />
          </button>
        </div>

        <div v-else-if="step === 1" :key="1" class="panel">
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

        <div v-else :key="2" class="panel">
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

      <p v-if="error" class="err reveal" style="--d: 220ms">{{ error }}</p>
      <p class="foot">One room code · Two people · Works on phone and desktop</p>
    </div>
  </div>
</template>

<style scoped>
.setup {
  height: 100%;
  height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: calc(24px + var(--safe-t)) 20px calc(24px + var(--safe-b));
  overflow-y: auto;
}

.wrap {
  width: 100%;
  max-width: 400px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.logo { width: 62px; height: 62px; border-radius: 16px; margin-bottom: 18px; box-shadow: var(--shadow); }

.panel { width: 100%; display: flex; flex-direction: column; gap: 14px; align-items: stretch; }
.panel h1 { margin-bottom: 2px; }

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
.foot { margin-top: 26px; color: var(--muted); font-size: 12.5px; }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
