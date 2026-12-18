import { send, serverNow } from './store.js'

const DRIFT = 1.2

export function sendEvt(evt) {
  send({ type: 'movie', evt })
}

export function applyEvt(msg, video) {
  const evt = msg.evt || {}
  const ts = msg.ts || serverNow()
  switch (evt.a) {
    case 'play': {
      const target = evt.pos + ((serverNow() - ts) * (evt.rate || 1)) / 1000
      if (video.paused || Math.abs(video.currentTime - target) > DRIFT) video.currentTime = target
      video.play().catch(() => {})
      break
    }
    case 'pause': {
      if (Math.abs(video.currentTime - evt.pos) > DRIFT) video.currentTime = evt.pos
      video.pause()
      break
    }
    case 'seek': {
      if (Math.abs(video.currentTime - evt.pos) > 0.4) video.currentTime = evt.pos
      break
    }
    case 'rate': {
      video.playbackRate = evt.rate || 1
      if (evt.playing) {
        const target = evt.pos + ((serverNow() - ts) * (evt.rate || 1)) / 1000
        if (Math.abs(video.currentTime - target) > DRIFT) video.currentTime = target
        video.play().catch(() => {})
      }
      break
    }
    case 'buffering': {
      if (evt.on) video.pause()
      else {
        const target = evt.pos + ((serverNow() - ts) * (video.playbackRate || 1)) / 1000
        if (Math.abs(video.currentTime - target) > DRIFT) video.currentTime = target
        video.play().catch(() => {})
      }
      break
    }
    case 'ended': {
      video.pause()
      if (Math.abs(video.currentTime - video.duration) > DRIFT && isFinite(video.duration)) {
        video.currentTime = video.duration
      }
      break
    }
  }
}
