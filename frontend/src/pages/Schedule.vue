<template>
  <div class="h-full overflow-y-auto">
    <header class="flex h-12 items-center gap-2 border-b border-outline-gray-1 px-4">
      <span class="lucide-calendar-days size-4 text-ink-gray-5" />
      <h1 class="text-base font-semibold text-ink-gray-9">Schedule</h1>
      <span class="ml-2 text-xs text-ink-gray-5">{{ saveStatus }}</span>
      <div class="ml-auto flex items-center gap-2">
        <a v-if="s.on && s.time.length" :href="icsUrl" class="text-sm text-ink-blue-3 hover:underline">.ics</a>
      </div>
    </header>

    <div class="mx-auto flex max-w-5xl flex-col gap-6 p-6">
      <p v-if="message" class="text-sm" :class="error ? 'text-ink-red-3' : 'text-ink-gray-6'">{{ message }}</p>
      <LoadingIndicator v-if="!loaded" class="size-5" />

      <template v-if="loaded">
        <!-- Schedule on (left) and Send / Update (right) -->
        <section class="flex items-center justify-between gap-4 pb-2">
          <div class="flex items-center gap-3">
            <Switch v-model="s.on" @update:modelValue="changed" />
            <div>
              <div class="text-sm text-ink-gray-8">Schedule</div>
              <div class="text-xs text-ink-gray-5">Turn on when the schedule is ready to share with the team.</div>
            </div>
          </div>
          <div v-if="s.on" class="flex items-center gap-3">
            <span v-if="sentNote" class="text-xs text-ink-gray-5">{{ sentNote }}</span>
            <Button :variant="sendLabel === 'Sent' ? 'subtle' : 'solid'" :label="sendLabel" icon-left="lucide-send" :disabled="sendLabel === 'Sent' || sending" :loading="sending" @click="send" />
          </div>
        </section>

        <!-- Title and location -->
        <section class="grid grid-cols-1 gap-4 md:grid-cols-2">
          <FormControl v-model="s.title" label="Title" placeholder="Event name" @change="changed" />
          <FormControl v-model="s.location" label="Event location" placeholder="Venue" @change="changed" />
        </section>

        <!-- Time schedule -->
        <section class="flex flex-col gap-2">
          <h2 class="text-sm font-semibold text-ink-gray-8">Time schedule</h2>
          <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
            <table class="border-separate border-spacing-0 text-sm" :style="tableStyle(timeWidth)">
              <colgroup>
                <col style="width: 40px" />
                <col v-for="c in TIME_COLS" :key="c.key" :style="{ width: `${width(timeWidths, c)}px` }" />
                <col style="width: 40px" />
              </colgroup>
              <thead>
                <tr class="text-left text-sm text-ink-gray-5">
                  <th class="head px-0 text-center">#</th>
                  <th v-for="c in TIME_COLS" :key="c.key" class="head group/th relative">
                    <span class="block truncate">{{ c.label }}</span>
                    <span class="resize" title="Drag to resize" @mousedown.prevent="startResize($event, 'time', c)" @dblclick="resetWidth('time', c)" />
                  </th>
                  <th class="head" />
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, r) in s.time" :key="row._key" class="group">
                  <td class="row px-0 text-center text-sm text-ink-gray-4">{{ r + 1 }}</td>
                  <td class="row"><TextInput v-model="row.event_activity" placeholder="Setup day, dry run…" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row"><DateTimePicker v-model="row.from_datetime" format="DD MMM YYYY, HH:mm" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row"><DateTimePicker v-model="row.to_datetime" format="DD MMM YYYY, HH:mm" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row"><TextInput v-model="row.remark" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row text-center">
                    <button class="lucide-x size-4 text-ink-gray-4 hover:text-ink-red-3" aria-label="Remove row" @click="removeRow(s.time, row)" />
                  </td>
                </tr>
                <tr class="group cursor-pointer" @click="addTime">
                  <td class="row px-0 text-center text-sm text-ink-gray-4">+</td>
                  <td class="row px-2 text-ink-gray-4" :colspan="TIME_COLS.length + 1">Add row</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- Equipment schedule -->
        <section class="flex flex-col gap-2">
          <h2 class="text-sm font-semibold text-ink-gray-8">Item schedule</h2>
          <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
            <table class="border-separate border-spacing-0 text-sm" :style="tableStyle(equipWidth)">
              <colgroup>
                <col style="width: 40px" />
                <col v-for="c in EQUIP_COLS" :key="c.key" :style="{ width: `${width(equipWidths, c)}px` }" />
                <col style="width: 40px" />
              </colgroup>
              <thead>
                <tr class="text-left text-sm text-ink-gray-5">
                  <th class="head px-0 text-center">#</th>
                  <th v-for="c in EQUIP_COLS" :key="c.key" class="head group/th relative" :class="c.align === 'center' && 'text-center'">
                    <span class="block truncate">{{ c.label }}</span>
                    <span class="resize" title="Drag to resize" @mousedown.prevent="startResize($event, 'equipment', c)" @dblclick="resetWidth('equipment', c)" />
                  </th>
                  <th class="head" />
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, r) in s.equipment" :key="row._key" class="group">
                  <td class="row px-0 text-center text-sm text-ink-gray-4">{{ r + 1 }}</td>
                  <td class="row"><TextInput v-model="row.equipment_bundle" placeholder="LED screen, podium…" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row"><TextInput v-model="row.quantity" type="number" variant="ghost" class="cell-field qty-cell" @update:modelValue="changed" /></td>
                  <td class="row"><TextInput v-model="row.uom" placeholder="Nos" variant="ghost" class="cell-field uom-cell" @update:modelValue="changed" /></td>
                  <td class="row"><TextInput v-model="row.remark" variant="ghost" class="cell-field" @update:modelValue="changed" /></td>
                  <td class="row text-center">
                    <button class="lucide-x size-4 text-ink-gray-4 hover:text-ink-red-3" aria-label="Remove row" @click="removeRow(s.equipment, row)" />
                  </td>
                </tr>
                <tr class="group cursor-pointer" @click="addEquipment">
                  <td class="row px-0 text-center text-sm text-ink-gray-4">+</td>
                  <td class="row px-2 text-ink-gray-4" :colspan="EQUIP_COLS.length + 1">Add row</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- Note -->
        <section class="flex flex-col gap-2">
          <h2 class="text-sm font-semibold text-ink-gray-8">Note</h2>
          <FormControl v-model="s.note" type="textarea" placeholder="Anything the team should know…" @change="changed" />
        </section>

        <!-- What the team gets on Send / Update -->
        <section class="flex flex-col gap-2">
          <h2 class="text-sm font-semibold text-ink-gray-8">Notification preview</h2>
          <pre class="whitespace-pre-wrap font-sans text-xs text-ink-gray-4">{{ s.preview }}</pre>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup>
import { Button, DateTimePicker, FormControl, LoadingIndicator, Switch, TextInput } from 'frappe-ui'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'

const AUTOSAVE_MS = 800
const TIME_COLS = [
  { key: 'event_activity', label: 'Activity', w: 200 },
  { key: 'from_datetime', label: 'From', w: 200 },
  { key: 'to_datetime', label: 'To', w: 200 },
  { key: 'remark', label: 'Remark', w: 240 },
]
const EQUIP_COLS = [
  { key: 'equipment_bundle', label: 'Item', w: 240 },
  { key: 'quantity', label: 'Quantity', w: 80, align: 'center' },
  { key: 'uom', label: 'UOM', w: 72, align: 'center' },
  { key: 'remark', label: 'Remark', w: 260 },
]

const route = useRoute()
const project = computed(() => route.params.project)
const icsUrl = computed(() => `/api/method/project_planner.planner.schedule.schedule_ics?project=${encodeURIComponent(project.value)}`)

const s = reactive({ title: '', location: '', on: false, time: [], equipment: [], note: '', sent_at: null, changed: false, preview: '' })
const loaded = ref(false)
const saving = ref(false)
const sending = ref(false)
const pending = ref(false)
const dirtyAt = ref(0)
const message = ref('')
const sentNote = ref('')
const error = ref(false)
let nextKey = 0
let timer = null
let ready = false

// column widths, remembered per browser like the datasheet grid
const timeKey = 'planner:schedule-widths:time'
const equipKey = 'planner:schedule-widths:equipment'
const timeWidths = ref(readWidths(timeKey))
const equipWidths = ref(readWidths(equipKey))
const timeWidth = computed(() => 80 + TIME_COLS.reduce((sum, c) => sum + width(timeWidths.value, c), 0))
const equipWidth = computed(() => 80 + EQUIP_COLS.reduce((sum, c) => sum + width(equipWidths.value, c), 0))
const tableStyle = (w) => ({ tableLayout: 'fixed', width: `${w}px`, minWidth: '100%' })

function readWidths(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || '{}')
  } catch {
    return {}
  }
}

function saveWidths(key, widths) {
  try {
    localStorage.setItem(key, JSON.stringify(widths))
  } catch {
    // private window: widths last until the page closes
  }
}

const width = (widths, c) => widths[c.key] || c.w

const TABLES = { time: { widths: timeWidths, key: timeKey }, equipment: { widths: equipWidths, key: equipKey } }

function startResize(event, table, c) {
  const { widths, key } = TABLES[table]
  const x0 = event.clientX
  const w0 = width(widths.value, c)
  const move = (e) => (widths.value = { ...widths.value, [c.key]: Math.max(60, Math.round(w0 + e.clientX - x0)) })
  const up = () => {
    window.removeEventListener('mousemove', move)
    window.removeEventListener('mouseup', up)
    document.body.style.cursor = ''
    saveWidths(key, widths.value)
  }
  document.body.style.cursor = 'col-resize'
  window.addEventListener('mousemove', move)
  window.addEventListener('mouseup', up)
}

function resetWidth(table, c) {
  const { widths, key } = TABLES[table]
  const { [c.key]: _, ...rest } = widths.value
  widths.value = rest
  saveWidths(key, rest)
}

// the server and the pickers both use "YYYY-MM-DD HH:mm:ss"
const stamp = (value) => (value ? String(value).slice(0, 19) : '')

// Rows keep every field the classic planner stores; the table shows only some of them.
function toTime(row) {
  return { ...row, _key: nextKey++, from_datetime: stamp(row.from_datetime), to_datetime: stamp(row.to_datetime) }
}

function toEquipment(row) {
  return { ...row, _key: nextKey++ }
}

const sendLabel = computed(() => {
  if (!s.sent_at) return 'Send'
  return s.changed ? 'Update' : 'Sent'
})

const saveStatus = computed(() => {
  if (error.value) return ''
  if (saving.value) return 'Saving…'
  if (pending.value) return 'Unsaved changes'
  return loaded.value ? 'All changes saved' : ''
})

function changed() {
  if (!ready) return
  pending.value = true
  dirtyAt.value = Date.now()
  message.value = ''
  sentNote.value = ''
  clearTimeout(timer)
  timer = setTimeout(save, AUTOSAVE_MS)
}

function addTime() {
  const last = s.time.length ? stamp(s.time[s.time.length - 1].from_datetime).slice(0, 10) : new Date().toISOString().slice(0, 10)
  s.time.push(toTime({ event_activity: '', from_datetime: `${last} 09:00:00`, to_datetime: `${last} 10:00:00`, remark: '' }))
  changed()
}

function addEquipment() {
  s.equipment.push(toEquipment({ equipment_bundle: '', quantity: 1, uom: '', remark: '' }))
  changed()
}

function removeRow(list, row) {
  list.splice(list.indexOf(row), 1)
  changed()
}

function apply(data) {
  s.title = data.title || ''
  s.location = data.location || ''
  s.on = !!data.on
  s.time = (data.time || []).map(toTime)
  s.equipment = (data.equipment || []).map(toEquipment)
  s.note = data.note || ''
  s.sent_at = data.sent_at || null
  s.changed = !!data.changed
  s.preview = data.preview || ''
}

function payload() {
  // "YYYY-MM-DD HH:mm" from the picker or "YYYY-MM-DD HH:mm:ss" from the server: keep the minutes, add the seconds once
  const withSeconds = (value) => (value ? value.replace('T', ' ').slice(0, 16) + ':00' : '')
  return {
    time: s.time.map(({ _key, from_datetime, to_datetime, ...rest }) => ({ ...rest, from_datetime: withSeconds(from_datetime), to_datetime: withSeconds(to_datetime) })),
    equipment: s.equipment.map(({ _key, ...rest }) => rest),
    note: s.note,
    title: s.title,
    location: s.location,
    on: s.on,
  }
}

async function save() {
  clearTimeout(timer)
  if (saving.value) return
  saving.value = true
  error.value = false
  const sentAt = dirtyAt.value
  try {
    const data = await api.saveSchedule(project.value, payload())
    // Rows are not rebuilt after a save: rebuilding them moved the table while typing.
    s.sent_at = data.sent_at || null
    s.changed = !!data.changed
    s.preview = data.preview || ''
    if (dirtyAt.value === sentAt) {
      pending.value = false
    } else {
      changed()
    }
  } catch (e) {
    error.value = true
    message.value = e.messages?.[0] || e.message || 'Could not save the schedule'
  } finally {
    saving.value = false
  }
}

async function send() {
  sending.value = true
  error.value = false
  try {
    if (pending.value) await save()
    apply(await api.sendSchedule(project.value))
    sentNote.value = 'Sent to the team'
  } catch (e) {
    error.value = true
    message.value = e.messages?.[0] || e.message || 'Could not send the schedule'
  } finally {
    sending.value = false
  }
}

async function load() {
  ready = false
  loaded.value = false
  try {
    apply(await api.schedule(project.value))
    pending.value = false
  } catch (e) {
    error.value = true
    message.value = e.messages?.[0] || e.message || 'Could not load the schedule'
  } finally {
    loaded.value = true
    ready = true
  }
}

onMounted(load)
watch(project, load)
</script>

<style scoped>
/* the datasheet grid look (ListGrid.vue): soft header, quiet rows, fields that show only on hover or focus */
.head {
  @apply sticky top-0 h-8 border-b border-r border-outline-gray-2 bg-surface-gray-1 px-3 text-[13px] font-normal text-ink-gray-6;
}
.row {
  @apply h-8 border-b border-r border-outline-gray-2 bg-surface-base align-middle group-hover:bg-surface-gray-1;
}
/* a fixed height keeps every row the same size while typing and after adding one */
.cell-field {
  @apply h-8 w-full min-w-0;
}
/* the quantity is centred, its number inside the field too */
.qty-cell :deep(input),
.uom-cell :deep(input) {
  text-align: center;
}
.resize {
  @apply absolute inset-y-0 -right-1 z-10 w-2 cursor-col-resize hover:bg-surface-gray-3 active:bg-surface-gray-4;
}
</style>
