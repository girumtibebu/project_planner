<template>
  <!-- An item list (e.g. a department's tech BOM): the working table the tech team edits, and under it
       the table as the warehouse has it. The page text goes below both. -->
  <div class="mb-8" :data-planner-list="page.name">
    <!-- working table -->
    <div class="mb-2 flex flex-wrap items-center gap-x-3 gap-y-2">
      <h3 class="text-base font-semibold text-ink-gray-9">{{ req.enabled ? 'Working list' : 'Items' }}</h3>
      <span class="text-sm text-ink-gray-5">
        {{ lines.length }} line{{ lines.length === 1 ? '' : 's' }}<template v-if="req.enabled && external"> · {{ lines.length - external }} internal, {{ external }} vendor or purchase</template>
      </span>
      <span v-if="req.unsent" class="flex items-center gap-1.5 text-sm text-ink-amber-7"><span class="size-1.5 rounded-full bg-surface-amber-5" /> Changes not sent</span>
      <span v-else-if="req.enabled && !req.sent" class="text-sm text-ink-gray-5">{{ req.request ? 'Not sent yet. Other lists of this project are with the warehouse.' : 'Not sent yet' }}</span>
      <div class="ml-auto flex flex-wrap items-center gap-2 max-md:w-full max-md:justify-between">
      <Button v-if="canWrite && listCompany" variant="subtle" label="Load items" icon-left="lucide-package-plus" @click="salesOpen = true" />
      <Button
        v-if="req.enabled && canWrite && (!req.sent || req.unsent || answer === 'Rejected')"
        
        variant="solid"
        :label="sendLabel"
        icon-left="lucide-send"
        :loading="sending"
        :disabled="lines.length === external"
        :title="lines.length === external ? 'Only internal items go to the warehouse' : ''"
        @click="send"
      />
    </div>
    </div>

    <div ref="scroller" class="max-h-[70vh] overflow-auto rounded-lg border border-outline-gray-2" @keydown="onKey">
      <table class="border-separate border-spacing-0 text-sm" :style="{ tableLayout: 'fixed', width: '100%', minWidth: `${minTable}px` }">
        <colgroup>
          <col style="width: 40px" />
          <col v-for="c in cols" :key="c.key" :style="c.flex && !widths[c.key] ? {} : { width: `${width(c)}px` }" />
          <col style="width: 40px" />
        </colgroup>
        <thead>
          <tr class="text-left text-sm text-ink-gray-5">
            <th class="head sticky left-0 max-md:static z-40 px-0 text-center">#</th>
            <th v-for="(c, ci) in cols" :key="c.key" class="head group/th relative" :class="[ci === 0 && 'sticky left-10 max-md:static z-40', c.align === 'right' && 'text-right', c.align === 'center' && 'text-center']">
              <span class="block truncate">{{ c.label }}</span>
              <span class="resize" title="Drag to resize" @mousedown.prevent="startResize($event, c)" @dblclick="resetWidth(c)" />
            </th>
            <th class="head" />
          </tr>
        </thead>
        <tbody>
          <tr v-for="(line, r) in lines" :key="line.name" class="group">
            <td class="row sticky left-0 max-md:static z-10 px-0 text-center text-sm text-ink-gray-4">
              <span v-if="isUnsent(line)" class="inline-block size-1.5 rounded-full bg-surface-amber-5" title="Changed since the list was sent" />
              <template v-else>{{ r + 1 }}</template>
            </td>
            <td class="row sticky left-10 max-md:static z-10">
              <ItemPicker :model-value="line.item" :options="itemOptions" :disabled="!canWrite" :readonly="!isEditing(r, 0)" :data-r="r" data-c="0" @mousedown="cellDown($event, r, 0)" @blur="editing = null" @commit="(v) => save(line, 'item', v)" />
            </td>
            <td class="row">
              <input type="number" min="0" step="any" :value="line.qty" :disabled="!canWrite" :readonly="!isEditing(r, 1)" @mousedown="cellDown($event, r, 1)" @blur="editing = null" class="cell text-center tabular-nums" :data-r="r" data-c="1" @change="save(line, 'qty', num($event.target.value))" />
            </td>
            <td class="row">
              <select :value="line.unit" :disabled="!canWrite" class="cell cell-select text-center" :data-r="r" data-c="2" @mousedown="cellDown($event, r, 2)" @blur="editing = null" @change="save(line, 'unit', $event.target.value)">
                <option v-for="u in UNITS" :key="u" :value="u">{{ u }}</option>
              </select>
            </td>
            <td class="row">
              <select :value="line.sourcing || 'Internal'" :disabled="!canWrite" class="cell cell-chip" @mousedown="cellDown($event, r, 3)" @blur="editing = null" :class="SOURCE_COLOR[line.sourcing]" :data-r="r" data-c="3" @change="save(line, 'sourcing', $event.target.value)">
                <option v-for="o in SOURCES" :key="o" :value="o">{{ o }}</option>
              </select>
            </td>
            <td class="row">
              <input :value="line.note" :disabled="!canWrite" :readonly="!isEditing(r, 4)" @mousedown="cellDown($event, r, 4)" @blur="editing = null" class="cell text-ink-gray-6" :data-r="r" data-c="4" @change="save(line, 'note', $event.target.value)" />
            </td>
            <td v-for="(c, ci) in techCols" :key="c.key" class="row">
              <ExtraCell :column="c" :value="extra(line)[c.key]" :disabled="!canWrite" :data-r="r" :data-c="5 + ci" @change="(v) => saveExtra(line, c.key, v)" />
            </td>
            <td class="row px-0 text-center align-middle">
              <button v-if="canWrite" class="inline-flex items-center justify-center rounded p-1 align-middle text-ink-gray-4 opacity-0 hover:bg-surface-gray-3 hover:text-ink-red-4 focus:opacity-100 group-hover:opacity-100" :aria-label="`Remove ${line.item}`" @click="remove(line)">
                <span class="lucide-trash-2 block size-3.5" />
              </button>
            </td>
          </tr>
          <tr v-if="canWrite" class="group">
            <td class="row sticky left-0 max-md:static z-10 px-0 text-center align-middle text-ink-gray-4"><span class="lucide-plus mx-auto block size-4" /></td>
            <td class="row sticky left-10 max-md:static z-10">
              <ItemPicker ref="addInput" v-model="draft" :options="itemOptions" placeholder="Add item, then Enter" @commit="add" />
              
            </td>
            <td v-for="c in cols.slice(1)" :key="c.key" class="row" />
            <td class="row" />
          </tr>
          <tr v-else-if="!lines.length">
            <td :colspan="cols.length + 2" class="py-8 text-center text-sm text-ink-gray-5">No items yet.</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- the table as the warehouse has it, with its answer -->
    <div v-if="req.sent" class="mt-8">
      <div class="mb-2 flex flex-wrap items-center gap-x-3 gap-y-2">
        <h3 class="text-base font-semibold text-ink-gray-9">With the warehouse</h3>
        <Badge :label="badge.label" :theme="badge.theme" />
        <span class="text-sm text-ink-gray-5">{{ sentText }}</span>
        <Dropdown v-if="canWrite" class="ml-auto" :options="[{ label: 'Withdraw from warehouse', icon: 'lucide-undo-2', onClick: withdraw }]" placement="right">
          <Button variant="ghost" icon="lucide-ellipsis" />
        </Dropdown>
      </div>
      <div v-if="answer === 'Rejected'" class="mb-2 rounded-md bg-surface-red-1 px-3 py-2 text-sm text-ink-red-4">
        <b>Rejected by {{ memberName(req.section.answered_by) }}:</b> {{ req.section.reject_reason }}
        <span class="text-ink-gray-6">Change the working list if needed and send it again.</span>
      </div>
      <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
        <table class="border-separate border-spacing-0 text-sm" :style="{ tableLayout: 'fixed', width: '100%', minWidth: `${sentMin}px` }">
          <colgroup>
            <col style="width: 40px" />
            <col v-for="c in sentCols" :key="c.key" :style="c.flex && !widths[c.key] ? {} : { width: `${width(c)}px` }" />
            <col style="width: 40px" />
          </colgroup>
          <thead>
            <tr class="text-left text-sm text-ink-gray-5">
              <th class="head px-0 text-center">#</th>
              <th v-for="c in sentCols" :key="c.key" class="head" :class="[c.align === 'right' && 'text-right', c.align === 'center' && 'text-center']"><span class="block truncate">{{ c.label }}</span></th>
              <th class="head" />
            </tr>
          </thead>
          <tbody>
            <tr v-for="(line, r) in req.lines" :key="line.source" class="text-ink-gray-7">
              <td class="row px-0 text-center text-sm text-ink-gray-4">{{ r + 1 }}</td>
              <td class="row truncate px-2.5 text-ink-gray-8">
                {{ line.item }}
                <span v-if="line.changed" class="ml-1 text-xs text-ink-amber-7" title="Changed since the warehouse last accepted this list">changed</span>
              </td>
              <td class="row px-2.5 text-center tabular-nums">{{ line.qty }}</td>
              <td class="row px-2.5 text-center">{{ line.unit }}</td>
              <td class="row truncate px-2.5 text-ink-gray-6">{{ line.note }}</td>
              <td v-for="c in sentExtra" :key="c.key" class="row truncate px-2.5" :class="c.align === 'right' && 'text-right tabular-nums'">{{ shown(c, line.extra[c.key]) }}</td>
              <td class="row" />
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <SalesOrderItemsDialog v-model="salesOpen" :owner="ownerArg" @added="reloadLines" />
  </div>
</template>

<script setup>
import { computed, defineComponent, h, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ItemPicker from './ItemPicker.vue'
import SalesOrderItemsDialog from './SalesOrderItemsDialog.vue'
import { Badge, Button, Dropdown, toast } from 'frappe-ui'
import { api } from '../api'
import { confirmAction } from '../confirm'
import { ctx, fail, memberName } from '../store'
import { timeAgo } from '../utils'
import { dragScroll } from '../dragScroll'

const scroller = ref(null)
let stopDrag = null
onMounted(() => (stopDrag = dragScroll(scroller.value)))
onBeforeUnmount(() => stopDrag?.())

const props = defineProps({ page: { type: Object, required: true } })

const UNITS = ['pcs', 'sqm', 'm', 'pair', 'set', 'kit', 'lot']
// where an item comes from: the tech team decides; only internal items go to the warehouse
const SOURCES = ['Internal', 'Vendor', 'Purchase']
const SOURCE_COLOR = { Vendor: 'text-ink-blue-3', Purchase: 'text-ink-amber-7' }
const FIELDS = ['name', 'item', 'qty', 'unit', 'sourcing', 'note', 'extra', 'tech_modified', 'sort_order']

// the items the list may use: those of its template's company (empty for a list with no company)
const itemOptions = ref([])
const listCompany = ref(null)
const ownerArg = computed(() => (props.page.datasheet ? { datasheet: props.page.name } : { page: props.page.name }))
const salesOpen = ref(false)
async function loadItemOptions() {
  const owner = props.page.datasheet ? { datasheet: props.page.name } : { page: props.page.name }
  try {
    const res = await api.itemOptions(owner)
    itemOptions.value = res.items
    listCompany.value = res.company
  } catch {
    itemOptions.value = []
  }
}
watch(() => props.page.name, loadItemOptions, { immediate: true })
const STATUS_BADGE = {
  Pending: { label: 'Waiting for warehouse', theme: 'orange' },
  Accepted: { label: 'Accepted', theme: 'green' },
  Rejected: { label: 'Rejected', theme: 'red' },
  'Checked out': { label: 'Checked out', theme: 'blue' },
  Returned: { label: 'Returned', theme: 'gray' },
}
const BUILT_IN = [
  { key: 'item', label: 'Item', w: 320, flex: true },
  { key: 'qty', label: 'Qty', w: 72, align: 'center' },
  { key: 'unit', label: 'Unit', w: 84, align: 'center' },
  { key: 'sourcing', label: 'Source', w: 112, align: 'center' },
  { key: 'note', label: 'Note', w: 240, flex: true },
]
const EXTRA_W = { Number: 110, Check: 80, Date: 150, Select: 150 }

const lines = ref([])
const external = computed(() => lines.value.filter((l) => l.sourcing && l.sourcing !== 'Internal').length)
const draft = ref('')
const addInput = ref(null)
const canWrite = computed(() => ctx.can.write)

// ── columns: the built-in four, then the list type's columns the tech team fills ──
const columns = ref([])
const techCols = computed(() => columns.value.filter((c) => c.filled_by !== 'Warehouse'))
const asCol = (c) => ({ key: c.key, label: c.label, w: EXTRA_W[c.field_type] || 180, align: c.field_type === 'Number' ? 'right' : null })
const cols = computed(() => [...BUILT_IN, ...techCols.value.map(asCol)])
watch(
  () => props.page.list_type,
  async (type) => {
    try {
      columns.value = type ? (await api.get('Planner List Type', type)).columns || [] : []
    } catch (err) {
      fail(err)
    }
    widths.value = readWidths()
  },
  { immediate: true },
)

// ── resizable columns, remembered per list type in this browser ──
const widths = ref({})
const widthKey = () => `planner:bom-widths-v2:${props.page.list_type || ''}`
function readWidths() {
  try {
    return JSON.parse(localStorage.getItem(widthKey()) || '{}')
  } catch {
    return {}
  }
}
function saveWidths() {
  try {
    localStorage.setItem(widthKey(), JSON.stringify(widths.value))
  } catch {
    // private window: widths last until the page closes
  }
}
const width = (c) => widths.value[c.key] || c.w
// the table never gets narrower than its columns: on a phone it scrolls sideways instead of squeezing
const minTable = computed(() => 80 + cols.value.reduce((sum, c) => sum + (c.flex && !widths.value[c.key] ? 200 : width(c)), 0))
function startResize(event, c) {
  const x0 = event.clientX
  const w0 = width(c)
  const move = (e) => (widths.value = { ...widths.value, [c.key]: Math.max(60, Math.round(w0 + e.clientX - x0)) })
  const up = () => {
    window.removeEventListener('mousemove', move)
    window.removeEventListener('mouseup', up)
    document.body.style.cursor = ''
    saveWidths()
  }
  document.body.style.cursor = 'col-resize' // stays the resize cursor even off the edge
  window.addEventListener('mousemove', move)
  window.addEventListener('mouseup', up)
}
function resetWidth(c) {
  const { [c.key]: _, ...rest } = widths.value
  widths.value = rest
  saveWidths()
}

// ── selection: a first click selects a cell; a second click (or typing) edits it ──
const editing = ref(null) // "row:col" of the cell being edited
const isEditing = (r, c) => editing.value === `${r}:${c}`
function cellDown(e, r, c) {
  const el = e.currentTarget
  if (el === document.activeElement) editing.value = `${r}:${c}` // second click
  else if (el.tagName === 'SELECT') {
    e.preventDefault() // first click on a list only selects it; the native list opens on the second click
    el.focus()
  }
}

// ── spreadsheet keys: arrows move between cells, Enter goes down, the last row's Enter goes to "Add item" ──
const caretAt = (el, end) => {
  try {
    if (el.tagName !== 'INPUT' || el.selectionStart == null) return true
    return end ? el.selectionEnd === el.value.length : el.selectionStart === 0 && el.selectionEnd === 0
  } catch {
    return true // number inputs have no caret position
  }
}
function onKey(e) {
  const el = e.target
  if (el.dataset?.r === undefined || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
  const r = Number(el.dataset.r)
  const c = Number(el.dataset.c)
  if (el.tagName === 'INPUT' && el.readOnly && e.key.length === 1) editing.value = `${r}:${c}` // typing edits a selected cell
  const moves = {
    ArrowDown: [r + 1, c],
    Enter: el.tagName === 'SELECT' ? null : [r + 1, c],
    ArrowUp: [r - 1, c],
    ArrowLeft: caretAt(el, false) ? [r, c - 1] : null,
    ArrowRight: caretAt(el, true) ? [r, c + 1] : null,
  }
  const to = moves[e.key]
  if (!to || (el.tagName === 'SELECT' && e.key.startsWith('Arrow') && e.key !== 'ArrowLeft' && e.key !== 'ArrowRight')) return
  e.preventDefault()
  focusCell(...to)
}
function focusCell(r, c) {
  if (r >= lines.value.length) return addInput.value?.focus()
  const el = document.querySelector(`[data-planner-list="${props.page.name}"] [data-r="${r}"][data-c="${Math.max(0, c)}"]`)
  if (!el) return
  el.focus()
  el.select?.()
}

// ── the warehouse request ──
const req = ref({ enabled: false })
async function loadRequest() {
  // a list page or a datasheet: the server says whether its type is picked from the warehouse
  req.value = await api.listRequest(props.page.name)
}
// a list page's lines belong to the page, a datasheet's lines to the datasheet
const ownerFilter = (name = props.page.name) => [[props.page.datasheet ? 'datasheet' : 'page', '=', name]]

// a row someone else changed: the list reloads
watch(
  () => ctx.revision,
  async () => {
    try {
      lines.value = await api.list('Planner List Line', FIELDS, ownerFilter(), 'sort_order asc, creation asc')
    } catch (err) {
      fail(err)
    }
  },
)

watch(
  () => props.page.name,
  async (page) => {
    try {
      ;[lines.value] = await Promise.all([api.list('Planner List Line', FIELDS, ownerFilter(page), 'sort_order asc, creation asc'), loadRequest()])
    } catch (err) {
      fail(err)
    }
  },
  { immediate: true },
)

// this list's own answer; once the items are out, an accepted list follows the request (Checked out, Returned)
const answer = computed(() => {
  const r = req.value
  if (!r.sent) return null
  return r.section.status === 'Accepted' && ['Checked out', 'Returned'].includes(r.request.status) ? r.request.status : r.section.status
})
const badge = computed(() => STATUS_BADGE[answer.value] || { label: 'Not sent', theme: 'gray' })
const sendLabel = computed(() => (answer.value === 'Rejected' && !req.value.unsent ? 'Send again' : req.value.request ? 'Send update' : 'Send to warehouse'))
const sentText = computed(() => {
  const r = req.value
  const by = r.sent_at ? `Sent ${timeAgo(r.sent_at)} by ${memberName(r.sent_by)}` : 'Sent'
  const version = r.request?.version ? `v${r.request.version} · ` : ''
  return r.section.status === 'Accepted' && r.section.answered_by ? `${version}${by} · accepted by ${memberName(r.section.answered_by)} ${timeAgo(r.section.answered_at)}` : version + by
})
// the sent table keeps the columns it was sent with (a column added later shows once the list is sent again)
const sentExtra = computed(() => techCols.value.filter((c) => (req.value.lines || []).some((l) => l.extra && c.key in l.extra)).map(asCol))
const sentCols = computed(() => [...BUILT_IN.filter((c) => c.key !== 'sourcing'), ...sentExtra.value])
// the warehouse table never gets narrower than its columns either: on a phone it scrolls sideways
const sentMin = computed(() => 80 + sentCols.value.reduce((sum, c) => sum + (c.flex && !widths.value[c.key] ? 200 : width(c)), 0))
const shown = (c, v) => (v == null || v === '' ? '' : v === 1 && columns.value.find((x) => x.key === c.key)?.field_type === 'Check' ? '✓' : v)
// Frappe datetimes ("2026-11-19 10:00:00.123456") compare correctly as strings
const isUnsent = (line) => Boolean(req.value.sent && req.value.sent_at && line.tech_modified > req.value.sent_at)

const sending = ref(false)
async function send() {
  sending.value = true
  try {
    req.value = await api.sendList(props.page.name)
    props.page.list_status = 'Sent to warehouse' // eslint-disable-line vue/no-mutating-props
    toast.success('Sent to the warehouse')
  } catch (err) {
    fail(err)
  } finally {
    sending.value = false
  }
}
async function withdraw() {
  const ok = await confirmAction({
    title: `Withdraw "${props.page.title}"?`,
    message: 'The warehouse request drops this list. You can send it again later.',
    action: 'Withdraw',
    danger: true,
  })
  if (!ok) return
  try {
    req.value = await api.withdrawList(props.page.name)
    props.page.list_status = 'Draft' // eslint-disable-line vue/no-mutating-props
  } catch (err) {
    fail(err)
  }
}

// ── lines ──
const extra = (line) => (typeof line.extra === 'string' ? JSON.parse(line.extra || '{}') : line.extra) || {}
const num = (v) => (v === '' ? 0 : Number(v))
const afterEdit = () => req.value.sent && loadRequest().catch(fail) // "Changes not sent" comes from the server

async function save(line, field, value) {
  if (field === 'item' && !value) return
  if ((line[field] ?? '') === value) return
  try {
    const doc = await api.setValue('Planner List Line', line.name, field, value)
    Object.assign(line, { [field]: doc[field], tech_modified: doc.tech_modified })
    afterEdit()
  } catch (err) {
    fail(err)
  }
}
async function saveExtra(line, key, value) {
  if ((extra(line)[key] ?? '') === (value ?? '')) return
  try {
    Object.assign(line, await api.setLineValue(line.name, key, value))
    afterEdit()
  } catch (err) {
    fail(err)
  }
}
async function reloadLines() {
  try {
    lines.value = await api.list('Planner List Line', FIELDS, ownerFilter(), 'sort_order asc, creation asc')
  } catch (err) {
    fail(err)
  }
}

async function add() {
  const item = draft.value.trim()
  if (!item) return
  try {
    const owner = props.page.datasheet ? { datasheet: props.page.name } : { page: props.page.name }
    lines.value.push(await api.insert({ doctype: 'Planner List Line', ...owner, item, qty: 1, unit: 'pcs', sort_order: lines.value.length }))
    draft.value = ''
    afterEdit()
    await nextTick()
    addInput.value?.focus() // keep typing items one after another
  } catch (err) {
    fail(err)
  }
}
async function remove(line) {
  try {
    await api.remove('Planner List Line', line.name)
    lines.value = lines.value.filter((l) => l !== line)
    afterEdit()
  } catch (err) {
    fail(err)
  }
}

/** One extra-column cell, by the column's type. Attributes (data-r, data-c) land on the field itself. */
const ExtraCell = defineComponent({
  props: { column: Object, value: [String, Number], disabled: Boolean },
  emits: ['change'],
  setup(p, { emit }) {
    return () => {
      const { field_type: type, options } = p.column
      if (type === 'Check')
        return h('input', { type: 'checkbox', checked: Boolean(p.value), disabled: p.disabled, class: 'mx-auto block size-4', onChange: (e) => emit('change', e.target.checked ? 1 : 0) })
      if (type === 'Select')
        return h(
          'select',
          { value: p.value ?? '', disabled: p.disabled, class: 'cell', onChange: (e) => emit('change', e.target.value) },
          ['', ...(options || '').split('\n').map((o) => o.trim()).filter(Boolean)].map((o) => h('option', { value: o }, o)),
        )
      const input = { Number: { type: 'number', step: 'any', class: 'cell text-right tabular-nums' }, Date: { type: 'date', class: 'cell' } }[type] || { class: 'cell' }
      return h('input', {
        ...input,
        value: p.value ?? '',
        disabled: p.disabled,
        onChange: (e) => emit('change', type === 'Number' && e.target.value !== '' ? Number(e.target.value) : e.target.value),
      })
    }
  },
})
</script>

<style scoped>
/* the Commercial Planner grid look: 32px rows, light borders, a soft gray header band, bare cells */
.head {
  @apply sticky top-0 h-8 border-b border-r border-outline-gray-2 bg-surface-gray-1 px-3 text-[13px] font-normal text-ink-gray-6;
}
.row {
  @apply h-8 border-b border-r border-outline-gray-2 bg-surface-base px-0 group-hover:bg-surface-gray-1;
  height: 32px;
  padding: 0;
}
/* bare text: no frame, no ring, no radius from the form base styles; the selected cell gets a soft tint */
.cell {
  height: 100%;
  width: 100%;
  min-width: 0;
  padding: 0 12px;
  background: transparent;
  font-size: 14px;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
  --tw-ring-shadow: 0 0 #0000 !important;
  --tw-ring-offset-shadow: 0 0 #0000 !important;
}
.cell:focus {
  background: rgba(0, 0, 0, 0.035) !important;
}
.cell::placeholder {
  color: #a3a3a3;
}
.cell:disabled {
  opacity: 0.8;
}
.resize {
  @apply absolute inset-y-0 -right-1 z-30 w-2 cursor-col-resize hover:bg-surface-gray-3 active:bg-surface-gray-4;
}
/* the sourcing choice as a small gray pill with a chevron */
.cell-chip {
  height: 22px !important;
  width: auto !important;
  margin: 5px 8px;
  padding: 0 22px 0 9px;
  border-radius: 9999px !important;
  background-color: #f1f1f1 !important;
  font-size: 12px;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23525252' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 7px center;
  background-size: 12px;
  cursor: pointer;
}
/* the Unit dropdown: plain text with a chevron, not the native box */
.cell-select {
  appearance: none;
  cursor: pointer;
  padding-right: 26px;
  background-color: transparent;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23a3a3a3' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 8px center;
  background-size: 12px;
}
/* the selected cell: a soft outline, as in the Commercial Planner */
td.row:focus-within {
  box-shadow: inset 0 0 0 1.5px #a3a3a3;
}
.cell:read-only {
  cursor: default;
}
/* the Source pill sits in the middle of its cell */
.cell-chip {
  display: block;
  margin: 5px auto !important;
}
</style>
