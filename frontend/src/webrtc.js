import { state, emit, on, send } from './store.js'

let pc = null
let localStream = null
let making = false
let pendingSignals = []
let pendingIce = []

const ICE = [
  { urls: 'stun:stun.l.google.com:19302' },
  { urls: 'stun:stun1.l.google.com:19302' },
]

async function start(localEl, remoteEl) {
  stop(true)
  if (!navigator.mediaDevices?.getUserMedia) return { ok: false, reason: 'unsupported' }
  try {
    localStream = await navigator.mediaDevices.getUserMedia({
      audio: true,
      video: {
        width: { ideal: 1920 },
        height: { ideal: 1080 },
        frameRate: { ideal: 30, max: 30 },
        facingMode: 'user',
      },
    })
  } catch {
    return { ok: false, reason: 'denied' }
  }
  localEl.srcObject = localStream
  createPC(localEl, remoteEl)
  return { ok: true }
}

function createPC(localEl, remoteEl) {
  if (pc) return
  pc = new RTCPeerConnection({ iceServers: ICE })
  const peer = pc
  const incomingStream = new MediaStream()
  for (const t of localStream.getTracks()) pc.addTrack(t, localStream)
  pc.onicecandidate = (e) => e.candidate && send({ type: 'signal', data: { ice: e.candidate } })
  pc.ontrack = (e) => {
    if (peer !== pc) return
    if (!incomingStream.getTracks().some((track) => track.id === e.track.id)) {
      incomingStream.addTrack(e.track)
    }
    state.remoteTrackCount = incomingStream.getTracks().length
    state.remoteStream = incomingStream
    remoteEl.srcObject = incomingStream
    remoteEl.play().catch(() => {})
  }
  pc.onconnectionstatechange = () => {
    state.rtcState = pc?.connectionState || 'new'
    emit('rtc', state.rtcState)
  }
  pc.oniceconnectionstatechange = () => {
    state.iceState = pc?.iceConnectionState || 'new'
  }
  pc.onsignalingstatechange = () => {
    state.signalingState = pc?.signalingState || 'stable'
  }
  state.rtcState = 'new'
  state.iceState = pc.iceConnectionState
  state.signalingState = pc.signalingState
  const signals = pendingSignals
  pendingSignals = []
  for (const signal of signals) handleSignal(signal)
  if (state.partnerConnected && state.me?.creator) negotiate()
}

async function negotiate(type = 'offer') {
  if (!pc || making) return
  making = true
  try {
    const description = type === 'answer' ? await pc.createAnswer() : await pc.createOffer()
    await pc.setLocalDescription(description)
    send({ type: 'signal', data: { desc: pc.localDescription } })
  } catch (e) {
    console.error(`WebRTC ${type} negotiation failed`, e)
  } finally {
    making = false
  }
}

function handleSignal({ data }) {
  if (!data) return
  if (!pc) {
    pendingSignals.push({ data })
    return
  }
  const peer = pc
  if (data.desc) {
    peer.setRemoteDescription(data.desc)
      .then(async () => {
        if (peer !== pc) return
        const candidates = pendingIce
        pendingIce = []
        for (const candidate of candidates) {
          try {
            await peer.addIceCandidate(candidate)
          } catch (e) {
            console.error('WebRTC ICE candidate failed', e)
          }
        }
        if (data.desc.type === 'offer') return negotiate('answer')
      })
      .catch((e) => console.error('WebRTC remote description failed', e))
  } else if (data.ice) {
    if (!peer.remoteDescription) {
      pendingIce.push(data.ice)
      return
    }
    peer.addIceCandidate(data.ice).catch((e) => console.error('WebRTC ICE candidate failed', e))
  }
}

function handlePartnerJoin() {
  if (pc && state.me?.creator) negotiate()
}

async function setBitrate(mbps) {
  if (!pc) return
  const cap = Math.round(mbps * 1e6)
  for (const s of pc.getSenders()) {
    if (s.track?.kind !== 'video') continue
    const p = s.getParameters()
    if (p.encodings && p.encodings.length) {
      p.encodings[0].maxBitrate = cap
      try {
        await s.setParameters(p)
      } catch (e) {
        console.error('Unable to update WebRTC video bitrate', e)
      }
    }
  }
}

function toggleMic(on) {
  localStream?.getAudioTracks().forEach((t) => (t.enabled = on))
}

function toggleCam(on) {
  localStream?.getVideoTracks().forEach((t) => (t.enabled = on))
}

function stop(preservePendingSignals = false) {
  if (pc) {
    pc.onconnectionstatechange = null
    pc.oniceconnectionstatechange = null
    pc.onsignalingstatechange = null
    pc.ontrack = null
    pc.onicecandidate = null
    pc.close()
    pc = null
  }
  localStream?.getTracks().forEach((t) => t.stop())
  localStream = null
  pendingIce = []
  if (!preservePendingSignals) pendingSignals = []
  state.remoteStream = null
  state.remoteTrackCount = 0
  state.rtcState = 'new'
  state.iceState = 'new'
  state.signalingState = 'stable'
}

on('signal', handleSignal)
on('partner_join', handlePartnerJoin)

export default { start, stop, setBitrate, toggleMic, toggleCam }
