import { reactive } from 'vue'
import net from './net.js'

export const state = reactive({
  view: 'setup',
  tab: 'call',
  name: '',
  code: '',
  me: null,
  partner: null,
  partnerConnected: false,
  rtcState: 'new',
  iceState: 'new',
  signalingState: 'stable',
  remoteStream: null,
  remoteTrackCount: 0,
  youtubeVideoId: '',
  youtubePlayback: null,
  movieSelection: null,
  moviePlayback: null,
  clockOffset: 0,
  error: '',
  chat: [],
  unread: 0,
})

const listeners = {}
const SAVED_ROOM_KEY = 'couch.lastRoom'

export function getSavedRoom() {
  try {
    const saved = JSON.parse(localStorage.getItem(SAVED_ROOM_KEY) || 'null')
    return saved && /^[A-Z2-9]{6}$/.test(saved.code) && typeof saved.name === 'string'
      ? saved
      : null
  } catch {
    return null
  }
}

function rememberRoom(code, name) {
  try {
    localStorage.setItem(SAVED_ROOM_KEY, JSON.stringify({ code, name }))
  } catch (e) {
    console.error('Unable to save room for reconnecting', e)
  }
}

export function on(evt, fn) {
  ;(listeners[evt] = listeners[evt] || []).push(fn)
}

export function off(evt, fn) {
  const a = listeners[evt]
  if (a) {
    const i = a.indexOf(fn)
    if (i > -1) a.splice(i, 1)
  }
}

export function emit(evt, data) {
  ;(listeners[evt] || []).forEach((f) => f(data))
}

export function serverNow() {
  return Date.now() + state.clockOffset
}

export function send(m) {
  net.send(m)
}

export function createRoom(name) {
  return fetch('/api/room', { method: 'POST' })
    .then((r) => r.json())
    .then((d) => {
      state.code = d.code
      state.name = name
      return net.connect(d.code, name).then((result) => {
        rememberRoom(d.code, name)
        return result
      })
    })
}

export function joinRoom(code, name) {
  state.code = code.toUpperCase()
  state.name = name
  return net.connect(state.code, name).then((result) => {
    rememberRoom(state.code, name)
    return result
  })
}

export function reset() {
  net.close()
  state.view = 'setup'
  state.tab = 'call'
  state.me = null
  state.partner = null
  state.partnerConnected = false
  state.remoteStream = null
  state.rtcState = 'new'
  state.iceState = 'new'
  state.signalingState = 'stable'
  state.chat = []
  state.remoteTrackCount = 0
  state.youtubeVideoId = ''
  state.youtubePlayback = null
  state.movieSelection = null
  state.moviePlayback = null
  state.unread = 0
  state.error = ''
}

net.onmessage = (m) => {
  switch (m.type) {
    case 'joined':
      state.me = { id: m.id, name: m.name, creator: m.creator }
      state.partner = m.partner
      state.partnerConnected = !!m.partner
      emit('joined', m)
      break
    case 'partner_join':
      state.partner = m.partner
      state.partnerConnected = true
      state.chat.push({ sys: true, text: `${m.partner.name} joined`, ts: Date.now() })
      if (state.movieSelection) send({ type: 'movie', evt: state.movieSelection })
      if (state.moviePlayback) send({ type: 'movie', evt: state.moviePlayback.evt })
      if (state.youtubeVideoId) {
        send({
          type: 'movie',
          evt: { source: 'youtube', a: 'load', videoId: state.youtubeVideoId },
        })
        if (state.youtubePlayback?.videoId === state.youtubeVideoId) {
          send({ type: 'movie', evt: state.youtubePlayback.evt })
        }
      }
      emit('partner_join', m)
      break
    case 'partner_leave':
      state.partnerConnected = false
      state.chat.push({ sys: true, text: `${m.name || 'Your partner'} left`, ts: Date.now() })
      emit('partner_leave', m)
      break
    case 'chat':
      state.chat.push(m)
      if (m.from !== state.me?.id && state.tab !== 'chat') state.unread++
      emit('chat', m)
      break
    case 'signal':
      emit('signal', m)
      break
    case 'movie':
      if (m.evt?.source === 'youtube') {
        if (m.evt.a === 'load') {
          if (/^[A-Za-z0-9_-]{11}$/.test(m.evt.videoId || '')) state.youtubeVideoId = m.evt.videoId
          state.youtubePlayback = null
          state.movieSelection = null
          state.moviePlayback = null
        } else {
          state.youtubePlayback = { evt: m.evt, ts: m.ts, videoId: state.youtubeVideoId }
        }
      } else if (m.evt?.a === 'select') {
        state.movieSelection = m.evt
        state.moviePlayback = null
        state.youtubeVideoId = ''
        state.youtubePlayback = null
      } else if (m.evt?.source) {
        state.moviePlayback = { evt: m.evt, ts: m.ts }
      }
      emit('movie', m)
      break
    case 'movie_added':
      emit('movie_added', m)
      break
    case 'movie_removed':
      emit('movie_removed', m)
      break
    case 'game':
      emit('game', m)
      break
    case 'pong':
      state.clockOffset = m.ts - Date.now()
      break
    case 'error':
      state.error = m.message
      break
  }
}
