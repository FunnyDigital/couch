<script setup>
import { ref, watch, nextTick } from 'vue'
import { state, send } from '../store.js'
import SvgIcon from '../icons.js'

const listEl = ref(null)
const text = ref('')

watch(
  () => state.chat.length,
  async () => {
    await nextTick()
    listEl.value?.scrollTo({ top: listEl.value.scrollHeight, behavior: 'smooth' })
  }
)

function submit() {
  const t = text.value.trim()
  if (!t) return
  send({ type: 'chat', text: t })
  text.value = ''
}
</script>

<template>
  <div class="view chat">
    <div class="head">
      <h1>Chat</h1>
      <p class="sub">
        <span v-if="state.partnerConnected">With {{ state.partner?.name }}</span>
        <span v-else>Waiting for your partner to join</span>
      </p>
    </div>

    <div ref="listEl" class="msgs scroll-y">
      <div v-if="!state.chat.length" class="empty">
        <SvgIcon name="message" :size="28" />
        <p class="sub">Say hi. Messages work even when the video call is off.</p>
      </div>
      <template v-for="(m, i) in state.chat" :key="i">
        <div v-if="m.sys" class="sys">{{ m.text }}</div>
        <div v-else class="row" :class="{ mine: m.from === state.me?.id }">
          <span v-if="m.from !== state.me?.id" class="who">{{ m.name }}</span>
          <div class="bubble">{{ m.text }}</div>
        </div>
      </template>
    </div>

    <div class="composer">
      <input
        v-model="text"
        class="input"
        placeholder="Type a message…"
        maxlength="2000"
        @keydown.enter="submit"
      />
      <button class="icon-btn send" :disabled="!text.trim()" @click="submit">
        <SvgIcon name="arrow" :size="19" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  max-width: 680px;
  margin: 0 auto;
  width: 100%;
  padding: 18px 18px 0;
  gap: 12px;
  height: 100%;
  min-height: 0;
}
.head { display: flex; flex-direction: column; gap: 2px; }

.msgs {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 6px 4px 12px;
}

.empty {
  margin: auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  text-align: center;
}

.sys {
  align-self: center;
  color: var(--muted);
  font-size: 12.5px;
  background: var(--card);
  border: 1px solid var(--border);
  padding: 4px 12px;
  border-radius: 999px;
}

.row { display: flex; flex-direction: column; gap: 3px; align-items: flex-start; max-width: 78%; }
.row.mine { align-self: flex-end; align-items: flex-end; }
.who { font-size: 11.5px; font-weight: 600; color: var(--muted); padding-left: 4px; }

.bubble {
  padding: 9px 14px;
  border-radius: 16px;
  background: var(--card);
  border: 1px solid var(--border);
  font-size: 14.5px;
  word-break: break-word;
  white-space: pre-wrap;
}
.row.mine .bubble { background: var(--acc); border-color: var(--acc); color: #10140c; }

.composer {
  display: flex;
  gap: 10px;
  padding: 4px 0 calc(16px + var(--safe-b));
}
.send { flex-shrink: 0; }
.send.on { background: var(--acc); color: #10140c; border-color: var(--acc); }
.send:disabled { opacity: 0.4; }
.send .ic { transform: rotate(0deg); }
</style>
