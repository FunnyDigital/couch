let ws = null
let attempts = 0
let pingTimer = null
let lastCode = ''
let lastName = ''
let handler = null

function connect(code, name) {
  lastCode = code
  lastName = name
  return new Promise((resolve, reject) => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    ws = new WebSocket(`${proto}://${location.host}/ws/${code}`)
    ws.onopen = () => {
      attempts = 0
      ws.send(JSON.stringify({ type: 'join', name }))
    }
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data)
      if (m.type === 'joined') {
        startPing()
        resolve(m)
      } else if (m.type === 'error') {
        reject(new Error(m.message))
      }
      if (handler) handler(m)
    }
    ws.onerror = () => reject(new Error('Could not reach the server'))
    ws.onclose = () => {
      stopPing()
      if (lastCode) {
        setTimeout(() => connect(lastCode, lastName).catch(() => {}), Math.min(15000, 1000 * 2 ** attempts++))
      }
    }
  })
}

function send(m) {
  if (ws && ws.readyState === 1) ws.send(JSON.stringify(m))
}

function close() {
  lastCode = ''
  lastName = ''
  stopPing()
  if (ws) {
    ws.onclose = null
    ws.close(1000)
    ws = null
  }
}

function startPing() {
  stopPing()
  pingTimer = setInterval(() => {
    if (ws && ws.readyState === 1) ws.send(JSON.stringify({ type: 'ping' }))
  }, 15000)
}

function stopPing() {
  if (pingTimer) clearInterval(pingTimer)
  pingTimer = null
}

export default {
  connect,
  send,
  close,
  set onmessage(fn) {
    handler = fn
  },
}
