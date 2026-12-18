<script setup>
import { ref, watch } from 'vue'
import { state, reset } from './store.js'
import webrtc from './webrtc.js'
import SvgIcon from './icons.js'
import Setup from './components/Setup.vue'
import VideoChat from './components/VideoChat.vue'
import MovieRoom from './components/MovieRoom.vue'
import GamesHub from './components/GamesHub.vue'
import ChatBar from './components/ChatBar.vue'

const tabs = [
  { id: 'call', label: 'Call', icon: 'video' },
  { id: 'movie', label: 'Movie', icon: 'film' },
  { id: 'games', label: 'Games', icon: 'gamepad' },
  { id: 'chat', label: 'Chat', icon: 'message' },
]

watch(
  () => state.tab,
  (t) => {
    if (t === 'chat') state.unread = 0
  }
)

const copied = ref(false)
async function copyLink() {
  try {
    await navigator.clipboard.writeText(`${location.origin}?r=${state.code}`)
    copied.value = true
    setTimeout(() => (copied.value = false), 1800)
  } catch {}
}

function leave() {
  webrtc.stop()
  reset()
}
</script>

<template>
  <Setup v-if="state.view === 'setup'" />
  <div v-else class="shell">
    <header class="topbar">
      <div class="brand">
        <img src="/icon.svg" alt="" class="logo" />
        <span class="brand-name">Couch</span>
      </div>
      <button class="pill code-pill" @click="copyLink" title="Copy invite link">
        <span class="dot" :class="{ live: state.partnerConnected }"></span>
        <b>{{ state.code }}</b>
        <SvgIcon :name="copied ? 'check' : 'link'" :size="15" />
      </button>
      <button class="icon-btn" @click="leave" title="Leave room">
        <SvgIcon name="phone-off" :size="19" />
      </button>
    </header>

    <nav class="rail">
      <button
        v-for="t in tabs"
        :key="t.id"
        class="rail-item"
        :class="{ active: state.tab === t.id }"
        @click="state.tab = t.id"
      >
        <SvgIcon :name="t.icon" :size="22" />
        <span>{{ t.label }}</span>
        <i v-if="t.id === 'chat' && state.unread" class="unread">{{ state.unread }}</i>
      </button>
    </nav>

    <main class="content">
      <KeepAlive>
        <VideoChat v-if="state.tab === 'call'" />
        <MovieRoom v-else-if="state.tab === 'movie'" />
        <GamesHub v-else-if="state.tab === 'games'" />
        <ChatBar v-else />
      </KeepAlive>
    </main>
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template: 'top top' auto 'rail main' 1fr / 78px 1fr;
  height: 100%;
  height: 100dvh;
}

.topbar {
  grid-area: top;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: calc(10px + var(--safe-t)) 16px 10px;
  border-bottom: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(12px);
  z-index: 20;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-right: auto;
}
.logo { width: 34px; height: 34px; border-radius: 9px; }
.brand-name { font-weight: 800; font-size: 18px; letter-spacing: -0.02em; }

.code-pill {
  letter-spacing: 0.06em;
  cursor: pointer;
}
.code-pill b { font-size: 15px; }

.rail {
  grid-area: rail;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 14px 0;
  background: var(--card);
  border-right: 1px solid var(--border);
}

.rail-item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  width: 66px;
  padding: 10px 4px;
  border-radius: 14px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.rail-item:hover { background: var(--bg); }
.rail-item:active { transform: scale(0.94); }
.rail-item.active { background: var(--acc-soft); color: var(--acc-dark); }

.unread {
  position: absolute;
  top: 4px;
  right: 10px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 9px;
  background: var(--acc);
  color: #fff;
  font-size: 10.5px;
  font-style: normal;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.content {
  grid-area: main;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  display: flex;
}
.content > * { flex: 1; min-width: 0; }

@media (max-width: 720px) {
  .shell {
    grid-template: 'top' auto 'main' 1fr 'rail' auto / 1fr;
  }
  .brand-name { display: none; }
  .topbar { padding: calc(8px + var(--safe-t)) 12px 8px; }
  .rail {
    flex-direction: row;
    justify-content: space-around;
    border-right: none;
    border-top: 1px solid var(--border);
    padding: 6px 8px calc(6px + var(--safe-b));
    gap: 2px;
  }
  .rail-item { width: auto; flex: 1; padding: 7px 4px; }
}
</style>
