<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { state, on, off, send } from '../../store.js'
import SvgIcon from '../../icons.js'

const ROWS = 6
const COLS = 7

const board = ref(Array(ROWS * COLS).fill(null))
const turn = ref('g')
const lastIdx = ref(null)
const myMark = computed(() => (state.me?.creator ? 'g' : 'o'))
const otherMark = computed(() => (myMark.value === 'g' ? 'o' : 'g'))

const winner = computed(() => {
  const last = lastIdx.value
  if (last == null || !board.value[last]) return null
  const r0 = Math.floor(last / COLS)
  const c0 = last % COLS
  const mark = board.value[last]
  const dirs = [[0, 1], [1, 0], [1, 1], [1, -1]]
  for (const [dr, dc] of dirs) {
    let n = 1
    for (const s of [1, -1]) {
      let r = r0 + dr * s
      let c = c0 + dc * s
      while (r >= 0 && r < ROWS && c >= 0 && c < COLS && board.value[r * COLS + c] === mark) {
        n++
        r += dr * s
        c += dc * s
      }
    }
    if (n >= 4) return mark
  }
  return null
})

const isDraw = computed(() => !winner.value && board.value.every((c) => c))
const myTurn = computed(() => !winner.value && !isDraw.value && turn.value === myMark.value && state.partnerConnected)

const status = computed(() => {
  if (winner.value) {
    if (winner.value === myMark.value) return 'You win!'
    return `${state.partner?.name} wins`
  }
  if (isDraw.value) return "It's a draw"
  if (!state.partnerConnected) return 'Waiting for your partner…'
  if (myTurn.value) return 'Your turn'
  return `${state.partner?.name}'s turn`
})

function drop(col) {
  if (!myTurn.value) return
  if (!apply(col, myMark.value)) return
  send({ type: 'game', game: 'c4', evt: { a: 'move', col } })
}

function apply(col, mark) {
  for (let r = ROWS - 1; r >= 0; r--) {
    const i = r * COLS + col
    if (!board.value[i]) {
      board.value[i] = mark
      lastIdx.value = i
      turn.value = mark === 'g' ? 'o' : 'g'
      return true
    }
  }
  return false
}

function doReset() {
  board.value = Array(ROWS * COLS).fill(null)
  lastIdx.value = null
  turn.value = 'g'
  send({ type: 'game', game: 'c4', evt: { a: 'reset' } })
}

function onGame(m) {
  if (m.game !== 'c4') return
  if (m.evt.a === 'move') apply(m.evt.col, otherMark.value)
  if (m.evt.a === 'reset') {
    board.value = Array(ROWS * COLS).fill(null)
    lastIdx.value = null
    turn.value = 'g'
  }
}

onMounted(() => on('game', onGame))
onBeforeUnmount(() => off('game', onGame))
</script>

<template>
  <div class="c4">
    <div class="statusbar">
      <span class="badge" :class="{ gray: !myTurn, warn: myTurn }">{{ status }}</span>
      <button class="btn ghost sm" @click="doReset">
        <SvgIcon name="refresh" :size="15" />
        Reset
      </button>
    </div>

    <div class="board">
      <button
        v-for="col in COLS"
        :key="'h' + col"
        class="col-btn"
        :disabled="!myTurn"
        @click="drop(col - 1)"
      ></button>
      <div v-for="(c, i) in board" :key="'c' + i" class="slot">
        <span v-if="c" class="token" :class="c"></span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.c4 { display: flex; flex-direction: column; gap: 16px; align-items: center; }

.statusbar {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  max-width: 420px;
  justify-content: space-between;
}

.board {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  grid-template-rows: 34px repeat(6, 1fr);
  gap: 8px;
  width: 100%;
  max-width: 420px;
  aspect-ratio: 7 / 7.2;
  background: var(--card);
  border: 1.5px solid var(--border);
  border-radius: 18px;
  padding: 12px;
}

.col-btn {
  background: var(--acc-soft);
  border-radius: 10px;
  opacity: 0.4;
  transition: opacity 0.15s ease, transform 0.12s ease;
}
.col-btn:not(:disabled) { opacity: 0.9; }
.col-btn:not(:disabled):hover { opacity: 1; transform: scale(1.04); }

.slot {
  border-radius: 50%;
  background: var(--bg);
  border: 1.5px solid var(--border);
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.token {
  width: 82%;
  height: 82%;
  border-radius: 50%;
  animation: drop 0.28s cubic-bezier(0.34, 1.4, 0.64, 1);
}
.token.g { background: var(--acc); box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.15); }
.token.o { background: var(--ink); box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.25); }

@keyframes drop {
  from { transform: translateY(-300%); opacity: 0.4; }
}
</style>
