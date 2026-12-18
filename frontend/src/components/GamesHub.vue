<script setup>
import { ref } from 'vue'
import { state } from '../store.js'
import SvgIcon from '../icons.js'
import TicTacToe from './games/TicTacToe.vue'
import Connect4 from './games/Connect4.vue'
import Pong from './games/Pong.vue'

const games = [
  { id: 'ttt', name: 'Tic-Tac-Toe', icon: 'grid', desc: 'The classic. Quick rounds, best of many.' },
  { id: 'c4', name: 'Connect 4', icon: 'columns', desc: 'Drop discs until one of you lines up four.' },
  { id: 'pong', name: 'Pong', icon: 'gamepad', desc: 'Real-time paddle duel. First to 5 wins.' },
]

const active = ref(null)
</script>

<template>
  <div class="view games scroll-y">
    <div v-if="!active" class="hub">
      <div class="head reveal" style="--d: 0ms">
        <h1>Games</h1>
        <p class="sub">Two-player games over your room — moves travel instantly.</p>
      </div>

      <div v-if="!state.partnerConnected" class="card note reveal" style="--d: 50ms">
        <SvgIcon name="sparkles" :size="18" />
        Waiting for your partner to join. You can peek at the games meanwhile.
      </div>

      <div class="cards">
        <button
          v-for="(g, i) in games"
          :key="g.id"
          class="card gcard reveal"
          :style="{ '--d': 80 + i * 55 + 'ms' }"
          @click="active = g.id"
        >
          <span class="gicon"><SvgIcon :name="g.icon" :size="26" /></span>
          <span class="gtext">
            <b>{{ g.name }}</b>
            <small>{{ g.desc }}</small>
          </span>
          <SvgIcon name="arrow" :size="18" class="garrow" />
        </button>
      </div>
    </div>

    <div v-else class="play">
      <button class="btn ghost sm back" @click="active = null">
        <SvgIcon name="arrow" :size="16" class="flip" />
        All games
      </button>
      <TicTacToe v-if="active === 'ttt'" />
      <Connect4 v-else-if="active === 'c4'" />
      <Pong v-else />
    </div>
  </div>
</template>

<style scoped>
.games { padding: 22px; }
.hub { max-width: 640px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }
.head { display: flex; flex-direction: column; gap: 4px; }

.note {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  color: var(--acc-dark);
  background: var(--acc-soft);
  border-color: transparent;
  font-size: 14px;
  font-weight: 500;
}

.cards { display: flex; flex-direction: column; gap: 12px; }
.gcard {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  text-align: left;
  transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
}
.gcard:hover { border-color: var(--acc); transform: translateY(-2px); box-shadow: var(--shadow); }

.gicon {
  width: 50px;
  height: 50px;
  border-radius: 14px;
  background: var(--acc-soft);
  color: var(--acc-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.gtext { flex: 1; display: flex; flex-direction: column; }
.gtext b { font-size: 16px; }
.gtext small { color: var(--muted); font-size: 13px; }
.garrow { color: var(--muted); }

.play { display: flex; flex-direction: column; gap: 14px; max-width: 640px; margin: 0 auto; }
.back { align-self: flex-start; }
.flip { transform: scaleX(-1); }

@media (max-width: 720px) {
  .games { padding: 14px; }
}
</style>
