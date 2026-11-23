// Drag the empty parts of a table sideways to scroll it. Fields, buttons and column handles keep their own mouse use.
const KEEP = 'input, select, textarea, button, a, [contenteditable], .resize, [data-no-drag]'

export function dragScroll(el) {
  if (!el) return () => {}
  let dragging = false
  let startX = 0
  let startLeft = 0

  const down = (e) => {
    if (e.button !== 0 || e.target.closest(KEEP)) return
    dragging = true
    startX = e.clientX
    startLeft = el.scrollLeft
    el.style.cursor = 'grabbing'
    el.style.userSelect = 'none'
  }
  const move = (e) => {
    if (dragging) el.scrollLeft = startLeft - (e.clientX - startX)
  }
  const up = () => {
    if (!dragging) return
    dragging = false
    el.style.cursor = ''
    el.style.userSelect = ''
  }

  el.addEventListener('mousedown', down)
  window.addEventListener('mousemove', move)
  window.addEventListener('mouseup', up)
  return () => {
    el.removeEventListener('mousedown', down)
    window.removeEventListener('mousemove', move)
    window.removeEventListener('mouseup', up)
  }
}
