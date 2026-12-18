export function makeDraggable(el, handle) {
  handle = handle || el
  handle.style.cursor = 'move'
  handle.style.touchAction = 'none'
  let on = false
  let sx = 0
  let sy = 0
  let ox = 0
  let oy = 0
  handle.addEventListener('pointerdown', (e) => {
    on = true
    sx = e.clientX
    sy = e.clientY
    const r = el.getBoundingClientRect()
    ox = r.left
    oy = r.top
    handle.setPointerCapture(e.pointerId)
  })
  handle.addEventListener('pointermove', (e) => {
    if (!on) return
    const parent = el.parentElement
    if (!parent) return
    const x = ox + e.clientX - sx
    const y = oy + e.clientY - sy
    el.style.left = Math.max(8, Math.min(x, parent.clientWidth - el.offsetWidth - 8)) + 'px'
    el.style.top = Math.max(8, Math.min(y, parent.clientHeight - el.offsetHeight - 8)) + 'px'
  })
  const stop = () => (on = false)
  handle.addEventListener('pointerup', stop)
  handle.addEventListener('pointercancel', stop)
}
