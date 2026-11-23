// Icons for views, pages, lists and groups: every Lucide icon Frappe UI ships, stored as its class name (e.g. lucide-star).
// An icon can carry a colour after a #, e.g. lucide-star#text-ink-green-7. Older items may still hold an emoji.
export function splitIcon(icon = '') {
  const [name = '', color = ''] = String(icon || '').split('#')
  return { name, color }
}
export const joinIcon = (name, color) => (!name ? '' : color ? `${name}#${color}` : name)
export const isLucide = (icon) => splitIcon(icon).name.startsWith('lucide-')
