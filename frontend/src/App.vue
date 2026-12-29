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
  { id: 'call', label: 'Call', detail: 'Video & voice', icon: 'video' },
  { id: 'movie', label: 'Watch', detail: 'Videos together', icon: 'film' },
  { id: 'games', label: 'Games', detail: 'Play a round', icon: 'gamepad' },
  { id: 'chat', label: 'Chat', detail: 'Send a message', icon: 'message' },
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
        <span class="brand-divider"></span>
        <span class="room-label">YOUR PRIVATE ROOM</span>
      </div>
      <div class="top-actions">
        <span class="presence" :class="{ online: state.partnerConnected }">
          <span class="dot"></span>
          {{ state.partnerConnected ? 'Together now' : 'Waiting for partner' }}
        </span>
        <button class="pill code-pill" @click="copyLink" :title="copied ? 'Invite link copied' : 'Copy invite link'">
          <SvgIcon :name="copied ? 'check' : 'link'" :size="15" />
          <span>{{ copied ? 'Link copied' : 'Invite' }}</span>
          <b>{{ state.code }}</b>
        </button>
        <button class="icon-btn leave-btn" @click="leave" title="Leave room" aria-label="Leave room">
          <SvgIcon name="phone-off" :size="18" />
        </button>
      </div>
    </header>

    <nav class="rail">
      <div class="rail-heading">YOUR SPACE</div>
      <button
        v-for="t in tabs"
        :key="t.id"
        class="rail-item"
        :class="{ active: state.tab === t.id }"
        :aria-current="state.tab === t.id ? 'page' : undefined"
        @click="state.tab = t.id"
      >
        <span class="rail-icon"><SvgIcon :name="t.icon" :size="19" /></span>
        <span class="rail-copy">
          <b>{{ t.label }}</b>
          <small>{{ t.detail }}</small>
        </span>
        <i v-if="t.id === 'chat' && state.unread" class="unread">{{ state.unread }}</i>
      </button>
      <div class="rail-footer">
        <span class="rail-avatar">{{ state.name?.slice(0, 1)?.toUpperCase() || 'Y' }}</span>
        <span class="rail-person">
          <b>{{ state.name }}</b>
          <small>{{ state.partnerConnected ? `With ${state.partner?.name}` : 'Room host' }}</small>
        </span>
      </div>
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
  grid-template: 'top top' 68px 'rail main' 1fr / 246px minmax(0, 1fr);
  min-width: 0;
  height: 100%;
  height: 100dvh;
  background:
    radial-gradient(ellipse at 100% 0%, rgba(184, 243, 107, 0.055), transparent 36%),
    var(--bg);
}

.topbar {
  grid-area: top;
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 20px;
  padding: calc(10px + var(--safe-t)) 26px 10px;
  border-bottom: 1px solid var(--border);
  background: rgba(10, 12, 16, 0.84);
  backdrop-filter: blur(12px);
  z-index: 20;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-right: auto;
}
.logo { width: 32px; height: 32px; border-radius: 10px; }
.brand-name { font-weight: 800; font-size: 17px; letter-spacing: -0.035em; }
.brand-divider { width: 1px; height: 20px; background: var(--border); margin: 0 3px; }
.room-label { color: var(--muted); font-size: 10px; font-weight: 700; letter-spacing: 0.13em; }

.top-actions { display: flex; min-width: 0; align-items: center; gap: 12px; }
.presence {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 550;
}
.presence .dot { color: #697180; }
.presence.online .dot { color: var(--acc); }
.code-pill { cursor: pointer; padding: 9px 12px; border-radius: 11px; font-size: 12px; }
.code-pill b {
  padding-left: 8px;
  border-left: 1px solid var(--border);
  color: var(--acc-dark);
  font-size: 12px;
  letter-spacing: 0.1em;
}
.leave-btn { width: 38px; height: 38px; border-radius: 12px; color: #f28a98; }

.rail {
  grid-area: rail;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 5px;
  padding: 25px 14px 14px;
  background: rgba(15, 18, 24, 0.74);
  border-right: 1px solid var(--border);
}
.rail-heading {
  padding: 0 12px 13px;
  color: #6f7785;
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 0.13em;
}

.rail-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  border-radius: 13px;
  color: var(--muted);
  text-align: left;
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.rail-item:hover { background: #191e27; color: var(--ink); }
.rail-item:active { transform: scale(0.94); }
.rail-item.active { background: rgba(184, 243, 107, 0.11); color: var(--acc-dark); }
.rail-icon {
  display: grid;
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  place-items: center;
  border: 1px solid transparent;
  border-radius: 11px;
  background: #1a1f28;
  color: #9ca4b2;
}
.rail-item.active .rail-icon { background: rgba(184, 243, 107, 0.13); color: var(--acc); }
.rail-copy { display: flex; flex-direction: column; gap: 1px; }
.rail-copy b { color: inherit; font-size: 13px; font-weight: 650; }
.rail-copy small { color: #7e8795; font-size: 11px; }

.unread {
  position: absolute;
  top: 12px;
  right: 12px;
  min-width: 19px;
  height: 19px;
  padding: 0 5px;
  border-radius: 10px;
  background: var(--acc);
  color: #10140c;
  font-size: 10.5px;
  font-style: normal;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.rail-footer {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: auto;
  padding: 14px 8px 5px;
  border-top: 1px solid var(--border);
}
.rail-avatar {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 50%;
  background: rgba(184, 243, 107, 0.14);
  color: var(--acc);
  font-size: 12px;
  font-weight: 750;
}
.rail-person { display: flex; flex-direction: column; min-width: 0; }
.rail-person b { overflow: hidden; color: var(--ink); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.rail-person small { overflow: hidden; color: var(--muted); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }

.content {
  grid-area: main;
  width: 100%;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  display: flex;
}
.content > * { flex: 1; min-width: 0; }

@media (max-width: 720px) {
  .shell {
    grid-template: 'top' auto 'main' minmax(0, 1fr) 'rail' auto / minmax(0, 1fr);
  }
  .brand-name, .brand-divider, .room-label, .presence, .rail-heading, .rail-copy, .rail-footer { display: none; }
  .topbar { min-height: 58px; padding: calc(8px + var(--safe-t)) 12px 8px; }
  .top-actions { gap: 8px; }
  .code-pill { padding: 8px 10px; }
  .rail {
    flex-direction: row;
    justify-content: space-around;
    border-right: none;
    border-top: 1px solid var(--border);
    padding: 6px 8px calc(6px + var(--safe-b));
    gap: 2px;
  }
  .rail-item { width: auto; flex: 1; justify-content: center; padding: 5px 4px; }
  .rail-icon { width: 40px; height: 34px; flex-basis: 40px; background: transparent; }
  .rail-item.active .rail-icon { background: rgba(184, 243, 107, 0.12); }
  .unread { top: 1px; right: calc(50% - 23px); }
}
</style>
