<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { state, on, off, send } from '../../store.js'
import SvgIcon from '../../icons.js'

const LINES = [
  [0, 1, 2], [3, 4, 5], [6, 7, 8],
  [0, 3, 6], [1, 4, 7], [2, 5, 8],
  [0, 4, 8], [2, 4, 6],
]

const board = ref(Array(9).fill(null))
const turn = ref('X')
const myMark = computed(() => (state.me?.creator ? 'X' : 'O'))
const otherMark = computed(() => (myMark.value === 'X' ? 'O' : 'X'))

const winLine = computed(() => {
  for (const l of LINES) {
    if (board.value[l[0]] && board.value[l[0]] === board.value[l[1]] && board.value[l[0]] === board.value[l[2]]) return l
  }
  return null
})
const winnerMark = computed(() => (winLine.value ? board.value[winLine.value[0]] : null))
const isDraw = computed(() => !winnerMark.value && board.value.every((c) => c))
const myTurn = computed(() => !winnerMark.value && !isDraw.value && turn.value === myMark.value && state.partnerConnected)

const status = computed(() => {
  if (winnerMark.value) {
    if (winnerMark.value === myMark.value) return 'You win!'
    return `${state.partner?.name} wins`
  }
  if (isDraw.value) return "It's a draw"
  if (!state.partnerConnected) return 'Waiting for your partner…'
  if (myTurn.value) return 'Your turn'
  return `${state.partner?.name}'s turn`
})

function move(i) {
  if (!myTurn.value || board.value[i]) return
  apply(i, myMark.value)
  send({ type: 'game', game: 'ttt', evt: { a: 'move', i, mark: myMark.value } })
}

function apply(i, mark) {
  board.value[i] = mark
  turn.value = mark === 'X' ? 'O' : 'X'
}

function doReset() {
  board.value = Array(9).fill(null)
  turn.value = 'X'
  send({ type: 'game', game: 'ttt', evt: { a: 'reset' } })
}

function onGame(m) {
  if (m.game !== 'ttt') return
  if (m.evt.a === 'move') apply(m.evt.i, m.evt.mark)
  if (m.evt.a === 'reset') {
    board.value = Array(9).fill(null)
    turn.value = 'X'
  }
}

onMounted(() => on('game', onGame))
onBeforeUnmount(() => off('game', onGame))
</script>

<template>
  <div class="ttt">
    <div class="statusbar">
      <span class="badge" :class="{ gray: !myTurn, warn: myTurn }">{{ status }}</span>
      <button class="btn ghost sm" @click="doReset">
        <SvgIcon name="refresh" :size="15" />
        Reset
      </button>
    </div>

    <div class="board">
      <button
        v-for="(c, i) in board"
        :key="i"
        class="cell"
        :class="{ win: winLine?.includes(i), x: c === 'X', o: c === 'O' }"
        :disabled="!!c || !myTurn"
        @click="move(i)"
      >
        <span v-if="c === 'X'" class="mark">X</span>
        <span v-else-if="c === 'O'" class="mark">O</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.ttt { display: flex; flex-direction: column; gap: 16px; align-items: center; }

.statusbar {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  max-width: 340px;
  justify-content: space-between;
}

.board {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  width: 100%;
  max-width: 340px;
  aspect-ratio: 1;
}

.cell {
  background: var(--card);
  border: 1.5px solid var(--border);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 44px;
  font-weight: 800;
  transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease;
}
.cell:not(:disabled):hover { border-color: var(--acc); transform: scale(1.03); }
.cell:not(:disabled):active { transform: scale(0.95); }
.cell:disabled { cursor: default; }
.cell.win { background: var(--acc-soft); border-color: var(--acc); }
.cell.x { color: var(--acc-dark); }
.cell.o { color: var(--ink); }
.mark { animation: pop 0.22s cubic-bezier(0.34, 1.56, 0.64, 1); }
@keyframes pop { from { transform: scale(0.3); opacity: 0; } }
</style>
