import {
  Room,
  RoomEvent,
  Track,
  VideoPreset,
  VideoPresets,
  VideoQuality,
} from 'livekit-client'
import { state } from './store.js'

const qualityLevels = {
  low: VideoQuality.LOW,
  medium: VideoQuality.MEDIUM,
  high: VideoQuality.HIGH,
}

let room = null
let remoteTracks = new Map()
const additionalRemoteVideoElements = new Set()
let localVideoElement = null
let remoteVideoElement = null

async function requestToken() {
  const response = await fetch(`/api/room/${encodeURIComponent(state.code)}/livekit-token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ member_id: state.me?.id }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.detail || 'Could not get a video call token')
  if (!data.url || !data.token) throw new Error('The video call server returned an invalid response')
  return data
}

function setRemoteStream(activeRoom) {
  if (room !== activeRoom) return
  const tracks = [...remoteTracks.values()]
  const stream = new MediaStream(tracks.map((track) => track.mediaStreamTrack))
  state.remoteStream = stream.getTracks().length ? stream : null
  const videoTrack = tracks.find((track) => track.kind === Track.Kind.Video)
  const elements = [remoteVideoElement, ...additionalRemoteVideoElements].filter(Boolean)
  for (const element of elements) {
    if (videoTrack) videoTrack.attach(element)
    element.srcObject = state.remoteStream
    if (state.remoteStream) {
      element.play().catch((error) => {
        console.error('Unable to play the remote LiveKit stream', error)
      })
    }
  }
}

function setLocalPreview(activeRoom) {
  if (room !== activeRoom) return
  const publication = activeRoom.localParticipant.getTrackPublication(Track.Source.Camera)
  const track = publication?.videoTrack
  if (!track || !localVideoElement) return
  track.attach(localVideoElement)
}

function clearCallState() {
  remoteTracks = new Map()
  if (localVideoElement) localVideoElement.srcObject = null
  if (remoteVideoElement) remoteVideoElement.srcObject = null
  localVideoElement = null
  remoteVideoElement = null
  state.remoteStream = null
  state.rtcState = 'new'
}

async function start(localEl, remoteEl) {
  stop()
  if (!navigator.mediaDevices?.getUserMedia) {
    return { ok: false, reason: 'unsupported' }
  }
  if (!state.code || !state.me?.id) {
    return { ok: false, reason: 'room' }
  }

  state.rtcState = 'connecting'
  let credentials
  try {
    credentials = await requestToken()
  } catch (error) {
    state.rtcState = 'failed'
    return { ok: false, reason: 'token', message: error.message }
  }

  localVideoElement = localEl
  remoteVideoElement = remoteEl
  const activeRoom = new Room({
    adaptiveStream: true,
    dynacast: true,
    videoCaptureDefaults: {
      resolution: VideoPresets.h720.resolution,
      facingMode: 'user',
      frameRate: 30,
    },
    publishDefaults: {
      simulcast: true,
      degradationPreference: 'maintain-framerate',
      videoEncoding: { maxBitrate: 1_500_000, maxFramerate: 30 },
      videoSimulcastLayers: [
        new VideoPreset(320, 180, 150_000, 15),
        new VideoPreset(640, 360, 500_000, 24),
      ],
    },
  })
  room = activeRoom
  activeRoom.on(RoomEvent.ConnectionStateChanged, (connectionState) => {
    if (room === activeRoom) state.rtcState = connectionState
  })
  activeRoom.on(RoomEvent.TrackSubscribed, (track) => {
    if (track.kind !== Track.Kind.Audio && track.kind !== Track.Kind.Video) return
    remoteTracks.set(track.mediaStreamTrack.id, track)
    setRemoteStream(activeRoom)
  })
  activeRoom.on(RoomEvent.TrackUnsubscribed, (track) => {
    remoteTracks.delete(track.mediaStreamTrack.id)
    if (track.kind === Track.Kind.Video) {
      if (remoteVideoElement) track.detach(remoteVideoElement)
      for (const element of additionalRemoteVideoElements) track.detach(element)
    }
    setRemoteStream(activeRoom)
  })
  activeRoom.on(RoomEvent.Disconnected, () => {
    if (room !== activeRoom) return
    clearCallState()
    state.rtcState = 'disconnected'
  })

  try {
    await activeRoom.connect(credentials.url, credentials.token)
  } catch (error) {
    stop()
    state.rtcState = 'failed'
    return { ok: false, reason: 'connect', message: error.message }
  }

  try {
    await activeRoom.localParticipant.enableCameraAndMicrophone()
    setLocalPreview(activeRoom)
    return { ok: true }
  } catch (error) {
    stop()
    state.rtcState = 'failed'
    return { ok: false, reason: 'media', message: error.message }
  }
}

function setQuality(level) {
  const publication = room?.localParticipant.getTrackPublication(Track.Source.Camera)
  const quality = qualityLevels[level]
  if (publication?.videoTrack && quality !== undefined) {
    publication.videoTrack.setPublishingQuality(quality)
  }
}

function attachRemoteVideo(element) {
  if (!element) return
  additionalRemoteVideoElements.add(element)
  const track = [...remoteTracks.values()].find((remoteTrack) => remoteTrack.kind === Track.Kind.Video)
  if (track) track.attach(element)
  element.srcObject = state.remoteStream
  if (state.remoteStream) {
    element.play().catch((error) => {
      console.error('Unable to play the remote LiveKit stream', error)
    })
  }
}

function detachRemoteVideo(element) {
  if (!element) return
  additionalRemoteVideoElements.delete(element)
  for (const track of remoteTracks.values()) {
    if (track.kind === Track.Kind.Video) track.detach(element)
  }
  element.srcObject = null
}

async function toggleMic(enabled) {
  if (!room) return
  try {
    await room.localParticipant.setMicrophoneEnabled(enabled)
  } catch (error) {
    console.error('Unable to update LiveKit microphone state', error)
    throw error
  }
}

async function toggleCam(enabled) {
  if (!room) return
  try {
    await room.localParticipant.setCameraEnabled(enabled)
    setLocalPreview(room)
  } catch (error) {
    console.error('Unable to update LiveKit camera state', error)
    throw error
  }
}

function stop() {
  const activeRoom = room
  room = null
  for (const element of additionalRemoteVideoElements) {
    for (const track of remoteTracks.values()) {
      if (track.kind === Track.Kind.Video) track.detach(element)
    }
  }
  additionalRemoteVideoElements.clear()
  clearCallState()
  if (activeRoom) {
    activeRoom.disconnect(true).catch((error) => {
      console.error('Unable to disconnect from LiveKit room', error)
    })
  }
}

export default {
  start,
  stop,
  setQuality,
  toggleMic,
  toggleCam,
  attachRemoteVideo,
  detachRemoteVideo,
}
