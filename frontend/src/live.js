// Live project data: who is on the same view, and the changes other people make.
// Every few seconds the open project asks the server (poll): the views people are on, and a stamp that moves when the project changes.
import { reactive } from 'vue'
import { api } from './api'
import { ctx, reloadQuietly } from './store'

// [{ user, scopes, editing }] for the open project
export const presence = reactive({ users: [] })

const POLL_MS = 4000
const mounted = new Map() // view scope -> how many screens show it
let lastEdit = 0
let lastStamp = new Map() // project -> the stamp last seen
let timer = null

export const touchEdit = () => (lastEdit = Date.now())
export const editedRecently = () => Date.now() - lastEdit < 30000

export function joinScope(scope) {
  mounted.set(scope, (mounted.get(scope) || 0) + 1)
}
export function leaveScope(scope) {
  const n = (mounted.get(scope) || 1) - 1
  if (n > 0) mounted.set(scope, n)
  else mounted.delete(scope)
}

async function tick() {
  const name = ctx.project?.name
  if (!name || document.hidden) return
  try {
    const r = await api.poll(name, [...mounted.keys()].join('|'), editedRecently() ? 1 : 0)
    if (ctx.project?.name !== name) return
    presence.users = r.users
    const before = lastStamp.get(name)
    lastStamp.set(name, r.stamp)
    // the project changed since the last look, and not by this person: show it
    if (before !== undefined && r.stamp !== before && r.by !== ctx.user) reloadQuietly()
  } catch {
    // the next poll tries again
  }
}

export function startLive() {
  if (!timer) timer = setInterval(tick, POLL_MS)
}
