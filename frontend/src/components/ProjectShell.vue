<template>
  <div class="flex h-full overflow-hidden bg-surface-base text-ink-gray-8">
    <aside
      :class="['relative z-50 flex h-full shrink-0 border-r border-outline-gray-1 max-md:!fixed max-md:inset-y-0 max-md:left-0 max-md:bg-surface-base max-md:shadow-xl max-md:transition-transform', drawerOpen ? 'max-md:translate-x-0' : 'max-md:-translate-x-full']"
    >
      <Sidebar v-model:collapsed="collapsed">
        <div class="px-2">
          <SidebarHeader
            :title="ctx.project?.project_name || route.params.project"
            :subtitle="subtitle"
            :logo="LOGO"
            :menu-items="menu"
          />
        </div>

        <div class="scroll-auto-hide flex-1 overflow-y-auto overflow-x-hidden px-2 pt-1">
          <nav class="flex flex-col gap-0.5">
            <SidebarRow v-for="row in navRows" :key="row.name" :row="row" :collapsed="collapsed" />
          </nav>

          <!-- groups: the core ones always exist; custom groups are for organising only. Edit groups to reorder, rename and move items. -->
          <template v-for="group in editGroups ? groupedSections : groupedSections.filter((g) => !g.hidden)" :key="group.key">
            <div v-if="group.rows.length || group.empty || editGroups" class="mt-4 flex flex-col gap-0.5" :class="group.hidden && 'opacity-50'" :data-group="group.key" @dragover="groupDragOver(group, $event)" @drop="groupDrop(group, $event)">
              <div class="flex items-center gap-1">
                <SidebarLabel v-if="!collapsed" divider class="flex-1"><span class="flex items-center gap-1.5"><ItemIcon v-if="group.icon" :icon="group.icon" class="size-3.5" />{{ group.label }}</span></SidebarLabel>
                <div v-else class="mx-auto my-2 h-px w-6 bg-outline-gray-2" />
                <template v-if="editGroups && !collapsed">
                  <Dropdown :options="groupMenu(group)" placement="right">
                    <Button variant="ghost" size="sm" icon="lucide-ellipsis" />
                  </Dropdown>
                  <span class="lucide-grip-vertical size-3.5 cursor-grab text-ink-gray-4" draggable="true" title="Drag to reorder the group" @dragstart="groupDragStart(group, $event)" @dragend="groupDragEnd" />
                </template>
              </div>
              <div
                v-for="row in group.rows"
                :key="row.name"
                data-row
                class="relative"
                :draggable="editGroups"
                @dragstart="editGroups && rowDragStart(row, $event)"
                @dragend="draggingRow = null"
                @dragover="!editGroups && ctx.can.manage && canDrop(group.key, row) && (($event.preventDefault()), (over = row.name))"
                @dragleave="over === row.name && (over = null)"
                @drop.prevent="!editGroups && ctx.can.manage && drop(row)"
              >
                <div v-if="over === row.name && !editGroups" class="pointer-events-none absolute inset-x-1 z-10 h-0.5 rounded bg-ink-gray-7" :class="dropBelow(row) ? '-bottom-px' : '-top-px'" />
                <SidebarRow
                  :row="row"
                  :menu="rowMenu(row)"
                  :collapsed="collapsed"
                  :can-drag="ctx.can.manage && row.kind !== 'items'"
                  :editing="editGroups"
                  :dragging="dragging?.name === row.name"
                  @dragstart="(e) => startDrag(group.key, row, e)"
                  @dragend="dragging = over = null"
                />
              </div>
              <div v-if="!group.rows.length && !collapsed" class="px-2 py-1 text-sm text-ink-gray-4">{{ group.empty }}</div>
              <SidebarRow
                v-if="group.newDatasheet && ctx.can.write"
                :row="{ name: 'new-datasheet', label: 'Add datasheet', icon: 'lucide-plus', to: { ...link('datasheets'), query: { new: 1 } }, active: route.name === 'datasheets' && !!route.query.new }"
                :collapsed="collapsed"
              />
              <SidebarRow
                v-if="group.newPage"
                :row="{ name: 'new-page', label: 'New page', icon: 'lucide-plus', to: link('pages'), active: route.name === 'pages' && !route.params.page && !route.query.new }"
                :collapsed="collapsed"
              />
              <SidebarRow
                v-if="group.newList && ctx.can.write && (ctx.task_types || []).length"
                :row="{ name: 'new-work-item', label: 'New work item', icon: 'lucide-plus', to: link('new-work-item'), active: route.name === 'new-work-item' }"
                :collapsed="collapsed"
              />
              <SidebarRow
                v-if="group.type && ctx.can.write"
                :row="{
                  name: `new-list:${group.type}`,
                  label: 'New list',
                  icon: 'lucide-plus',
                  to: { ...link('pages'), query: { new: 'list', type: group.type } },
                  active: route.name === 'pages' && !route.params.page && route.query.type === group.type,
                }"
                :collapsed="collapsed"
              />
            </div>
          </template>
          <button v-if="editGroups" class="mt-3 flex h-7 w-full items-center gap-2 rounded px-2 text-sm text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8" @click="addGroup">
            <span class="lucide-plus size-4" /> <span v-if="!collapsed">New group</span>
          </button>
          <button v-if="editGroups" class="flex h-7 w-full items-center gap-2 rounded px-2 text-sm text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8" @click="resetGroups">
            <span class="lucide-rotate-ccw size-4" /> <span v-if="!collapsed">{{ ctx.project?.template_title ? 'Reset to template' : 'Reset groups' }}</span>
          </button>

        </div>

        <div class="mt-auto flex flex-col gap-0.5 px-2 pb-2">
          <SidebarRow
            v-if="ctx.can.manage"
            :row="{ name: 'edit-groups', label: editGroups ? 'Done editing groups' : 'Edit groups', icon: editGroups ? 'lucide-check' : 'lucide-pencil', onClick: () => (editGroups = !editGroups) }"
            :collapsed="collapsed"
          />
          <div class="flex items-center gap-2 px-1.5 py-1 text-sm text-ink-gray-7" :class="collapsed && 'justify-center'" :title="userName">
            <Avatar :label="userName" :image="userImage" size="sm" />
            <span v-if="!collapsed" class="truncate">{{ userName }}</span>
          </div>
        </div>
      </Sidebar>
      <!-- the sidebar's edge, as ERPNext draws it: the line darkens on hover, with a cursor that points the way
           the panel will go; a click folds or opens it. The arrow on the edge, beside the user chip, appears
           while the edge is hovered and turns the way the panel moves. -->
      <div
        class="peer group absolute inset-y-0 -right-1 z-10 w-2 cursor-pointer"
        :style="{ cursor: collapsed ? 'e-resize' : 'w-resize' }"
        :title="collapsed ? 'Open sidebar' : 'Collapse sidebar'"
        @click="collapsed = !collapsed"
      >
        <span class="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-outline-gray-2 group-hover:w-0.5 group-hover:bg-ink-gray-6 group-active:bg-ink-gray-8" />
      </div>
      <button
        type="button"
        class="absolute -right-3 bottom-[14px] z-20 flex size-6 items-center justify-center rounded-full border border-outline-gray-2 bg-surface-base text-ink-gray-6 shadow-sm"
        :title="collapsed ? 'Open sidebar' : 'Collapse sidebar'"
        @click="collapsed = !collapsed"
      >
        <span class="lucide-chevron-left size-3.5 transition-transform" :class="collapsed && 'rotate-180'" />
      </button>
    </aside>
    <div v-if="drawerOpen" class="fixed inset-0 z-40 bg-black/30 md:hidden" @click="drawerOpen = false" />

    <div class="flex min-w-0 flex-1 flex-col max-md:pb-14">
      <div class="flex h-12 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-3 md:hidden">
        <Button variant="ghost" icon="lucide-menu" title="Menu" @click="drawerOpen = true" />
        <span class="truncate text-sm font-medium text-ink-gray-9">{{ ctx.project?.project_name || '' }}</span>
      </div>
      <div v-if="ctx.error" class="m-6 rounded border border-outline-red-2 bg-surface-red-1 p-4 text-ink-red-4">
        {{ ctx.error }}
      </div>
      <div v-else-if="!ctx.project" class="flex flex-1 items-center justify-center"><LoadingIndicator class="size-6" /></div>
      <slot v-else />
    </div>
    <nav class="fixed inset-x-0 bottom-0 z-30 flex h-14 items-center justify-around border-t border-outline-gray-1 bg-surface-base md:hidden">
      <RouterLink v-for="tab in mobileTabs" :key="tab.name" :to="tab.to" class="flex flex-1 flex-col items-center gap-0.5 text-xs text-ink-gray-6" active-class="text-ink-gray-9">
        <span :class="tab.icon" class="size-5" />{{ tab.label }}
      </RouterLink>
      <button type="button" class="flex flex-1 flex-col items-center gap-0.5 text-xs text-ink-gray-6" @click="drawerOpen = true">
        <span class="lucide-menu size-5" />Menu
      </button>
    </nav>

    <SetupDialog v-model="setupOpen" />
    <SaveTemplateDialog v-model="templateOpen" />
    <ConfirmDialog />
    <Dialog v-model="editOpen" :options="{ title: 'Rename' }">
      <template #body-content>
        <div class="flex items-center gap-2">
          <IconField v-model="editIcon" />
          <TextInput v-model="editTitle" placeholder="Name" class="flex-1" @keydown.enter="saveEdit" />
        </div>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button label="Cancel" @click="editOpen = false" />
          <Button variant="solid" label="Save" :disabled="!editTitle.trim()" @click="saveEdit" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
const IconField = defineAsyncComponent(() => import('./IconField.vue'))
import { TextInput } from 'frappe-ui'
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ItemIcon from './ItemIcon.vue'
import { Avatar, useTheme } from 'frappe-ui'
import { memberIndex, memberName } from '../store'
import { Button, Dialog, Dropdown, FormControl, LoadingIndicator, Sidebar, SidebarHeader, SidebarLabel } from 'frappe-ui'
import ConfirmDialog from './ConfirmDialog.vue'
import SidebarRow from './SidebarRow.vue'
import { confirmAction } from '../confirm'
import SaveTemplateDialog from './SaveTemplateDialog.vue'
import SetupDialog from './SetupDialog.vue'
import { api } from '../api'
import { ctx, fail, loadProject } from '../store'

const route = useRoute()
const router = useRouter()
const drawerOpen = ref(false)
watch(() => route.fullPath, () => (drawerOpen.value = false))
const mobileTabs = computed(() => [
  { name: 'items', label: 'Work items', icon: 'lucide-list-checks', to: link('items') },
  { name: 'overview', label: 'Overview', icon: 'lucide-layout-dashboard', to: link('overview') },
  { name: 'pages', label: 'Pages', icon: 'lucide-file-text', to: link('pages') },
  { name: 'schedule', label: 'Schedule', icon: 'lucide-calendar-days', to: link('schedule') },
])
const collapsed = ref(window.innerWidth < 1100)
const LOGO = '/assets/frappe/images/frappe-framework-logo.svg'
const LAYOUT_ICON = { List: 'lucide-list', Table: 'lucide-table', Kanban: 'lucide-square-kanban', Gantt: 'lucide-chart-gantt', Calendar: 'lucide-calendar' }
const PAGE_ICON = {
  List: 'lucide-table',
  Brief: 'lucide-notebook-pen',
  Debrief: 'lucide-clipboard-check',
  'Call Sheet': 'lucide-phone-call',
  'Run Sheet': 'lucide-list-ordered',
  Notes: 'lucide-file-text',
}

// ── dialogs ───────────────────────────────────────────────────────────────────
const setupOpen = ref(false)
const templateOpen = ref(false)
const notifyOpen = ref(false)
// a project made in the desk asks once how to set it up
watch(
  () => ctx.project && ctx.needs_setup && ctx.can.write,
  (needs) => (setupOpen.value = Boolean(needs)),
  { immediate: true },
)

const subtitle = computed(() => [ctx.project?.key, ctx.project?.status].filter(Boolean).join(' · '))
const deskLink = computed(() => `/app/project/${encodeURIComponent(route.params.project)}`)
const openDesk = () => (window.location.href = deskLink.value)
const { setTheme } = useTheme()
const userName = computed(() => memberName(ctx.user) || ctx.user)
const userImage = computed(() => memberIndex.value[ctx.user]?.user_image)
const menu = computed(() => [
  {
    label: 'Appearance',
    icon: 'lucide-sun-moon',
    submenu: [
      { label: 'Light', icon: 'lucide-sun', onClick: () => setTheme('light') },
      { label: 'Dark', icon: 'lucide-moon', onClick: () => setTheme('dark') },
      { label: 'System', icon: 'lucide-monitor', onClick: () => setTheme('system') },
    ],
  },
  ...(ctx.can.manage ? [{ label: 'Settings', icon: 'lucide-settings', onClick: () => router.push(link('settings')) }] : []),
  ...(ctx.can.manage ? [{ label: 'Save as template', icon: 'lucide-layout-template', onClick: () => (templateOpen.value = true) }] : []),
  { label: 'All projects', icon: 'lucide-folder-kanban', onClick: () => (window.location.href = '/project-planner') },
  { label: 'Back to desk', icon: 'lucide-arrow-left', onClick: openDesk },
  { label: 'Log out', icon: 'lucide-log-out', theme: 'red', onClick: () => (window.location.href = '/?cmd=web_logout') },
])

function link(name) {
  return { name, params: { project: route.params.project } }
}

// ── sections, in the project's own order ──────────────────────────────────────
const order = computed(() => ctx.sidebar?.order || [])
const rank = (name) => {
  const i = order.value.indexOf(name)
  return i === -1 ? 1e6 : i
}
const byRank = (rows) => [...rows].sort((a, b) => rank(a.name) - rank(b.name)) // stable: unranked keep their order

// a list is a list or table view that picks work items by type (Action plan, Run of show, Crew call sheet…)
const typeFilter = (view) => {
  try {
    const filters = typeof view.filters === 'string' ? JSON.parse(view.filters || '[]') : view.filters
    return (filters || []).find((f) => f[0] === 'type')
  } catch {
    return null
  }
}
// a view tied to one work item type is a list of that type, whatever its layout
const isList = (view) => Boolean(typeFilter(view))
// a list made from New work item is one of the Work items; a view saved from one is not
const isWorkList = (view) => Boolean(view.is_work_list)
function listIcon(view) {
  const [, operator, value] = typeFilter(view)
  const type = operator === 'in' && value?.length === 1 ? value[0] : operator === '=' ? value : null
  return ctx.types.find((t) => t.name === type)?.ep_icon || 'lucide-list-todo'
}

// ── groups: the core groups always exist; a project orders them, adds custom ones and moves items between them ──
const editGroups = ref(false)
const draggingRow = ref(null)
const draggingGroup = ref(null)
const groupedSections = computed(() => {
  const base = sections.value
  const saved = ctx.sidebar?.groups || []
  const placement = ctx.sidebar?.placement || {}
  const byKey = new Map(base.map((x) => [x.key, x]))
  const keys = saved.map((g) => g.key)
  for (const x of base) if (!keys.includes(x.key)) keys.push(x.key) // a new page category or list type joins at the end
  const custom = new Set(keys.filter((k) => !CORE_GROUPS.includes(k))) // every group that is not a core group
  const labelOf = Object.fromEntries(saved.map((g) => [g.key, g.label]))
  const hiddenOf = Object.fromEntries(saved.map((g) => [g.key, Boolean(g.hidden)]))
  const iconOf = Object.fromEntries(saved.map((g) => [g.key, g.icon]))
  const homeRows = base.flatMap((x) => x.rows.map((r) => ({ row: r, home: x.key })))
  return keys.map((key) => {
    const b = byKey.get(key)
    const rows = homeRows.filter(({ row, home }) => (placement[row.name] || home) === key).map(({ row }) => row)
    return {
      key,
      custom: custom.has(key),
      icon: iconOf[key] || null,
      label: CORE_GROUPS.includes(key) && b ? b.label : labelOf[key] || (b ? b.label : key),
      hidden: hiddenOf[key] || false,
      empty: b ? b.empty : custom.has(key) ? 'Drag items here' : ' ',
      newPage: b?.newPage,
      newList: b?.newList,
      newDatasheet: b?.newDatasheet,
      type: b?.type,
      rows,
    }
  })
})
function currentGroups() {
  return groupedSections.value.map((g) => ({ key: g.key, label: g.label, custom: g.custom, icon: g.icon || null, hidden: g.hidden }))
}
async function saveGroups(groups, placement) {
  try {
    await api.setSidebarGroups(ctx.project.name, groups, placement)
    await loadProject(ctx.project.name)
  } catch (err) {
    fail(err)
  }
}
const currentPlacement = () => ({ ...(ctx.sidebar?.placement || {}) })
function addGroup() {
  saveGroups([...currentGroups(), { key: `custom:${Date.now()}`, label: 'New group', custom: true }], currentPlacement())
}
function groupMenu(group) {
  const order = groupedSections.value
  const i = order.findIndex((g) => g.key === group.key)
  return [
    ...(group.custom ? [{ label: 'Rename', icon: 'lucide-pencil', onClick: () => openEdit({ kind: 'group', group, label: group.label, emoji: group.icon || '' }) }] : []),
    { label: group.hidden ? 'Show group' : 'Hide group', icon: group.hidden ? 'lucide-eye' : 'lucide-eye-off', onClick: () => toggleHidden(group) },
    { label: 'Move up', icon: 'lucide-arrow-up', disabled: i <= 0, onClick: () => moveGroup(group, -1) },
    { label: 'Move down', icon: 'lucide-arrow-down', disabled: i >= order.length - 1, onClick: () => moveGroup(group, 1) },
    ...(group.custom ? [{ label: 'Delete group', icon: 'lucide-trash-2', theme: 'red', onClick: () => removeGroup(group) }] : []),
  ]
}
async function resetGroups() {
  const ok = await confirmAction({
    title: ctx.project?.template_title ? `Reset to "${ctx.project.template_title}"?` : 'Reset the groups?',
    message: 'Custom groups are removed. Their items go back to their core group, and the core groups return to their default order.',
    action: 'Reset',
    danger: true,
  })
  if (!ok) return
  try {
    await api.resetGroups(ctx.project.name)
    await loadProject(ctx.project.name)
  } catch (err) {
    fail(err)
  }
}
function toggleHidden(group) {
  saveGroups(currentGroups().map((x) => (x.key === group.key ? { ...x, hidden: !group.hidden } : x)), currentPlacement())
}
function moveGroup(group, delta) {
  const order = currentGroups()
  const from = order.findIndex((g) => g.key === group.key)
  const to = from + delta
  if (to < 0 || to >= order.length) return
  ;[order[from], order[to]] = [order[to], order[from]]
  saveGroups(order, currentPlacement())
}
function removeGroup(group) {
  const placement = Object.fromEntries(Object.entries(currentPlacement()).filter(([, to]) => to !== group.key))
  saveGroups(currentGroups().filter((g) => g.key !== group.key), placement)
}
function rowDragStart(row, event) {
  draggingRow.value = row.name
  event.dataTransfer.setData('text/plain', row.name)
  event.dataTransfer.effectAllowed = 'move'
}
function groupDragStart(group, event) {
  draggingGroup.value = group.key
  event.dataTransfer.setData('text/plain', group.key)
  event.dataTransfer.effectAllowed = 'move'
}
function groupDragEnd() {
  draggingGroup.value = null
}
function groupDragOver(group, event) {
  if (!editGroups.value) return
  event.preventDefault()
}
function groupDrop(group, event) {
  if (!editGroups.value) return
  event.preventDefault()
  if (draggingGroup.value && draggingGroup.value !== group.key) {
    const order = currentGroups()
    const from = order.findIndex((g) => g.key === draggingGroup.value)
    const [moved] = order.splice(from, 1)
    order.splice(order.findIndex((g) => g.key === group.key), 0, moved)
    saveGroups(order, currentPlacement())
    draggingGroup.value = null
    return
  }
  const rowName = draggingRow.value || event.dataTransfer.getData('text/plain')
  draggingRow.value = null
  if (rowName) saveGroups(currentGroups(), { ...currentPlacement(), [rowName]: group.key })
}

const navRows = computed(() => [
  { name: 'home', label: 'Home', icon: 'lucide-house', to: { name: 'home' } },
  { name: 'overview', label: 'Overview', icon: 'lucide-layout-dashboard', to: link('overview'), active: route.name === 'overview' },
  { name: 'schedule', label: 'Schedule', icon: 'lucide-calendar-days', to: link('schedule'), active: route.name === 'schedule' },
])

// All items: every work item of the project, the default template of the Plan group
const allItemsRow = computed(() => ({
  kind: 'items',
  color: 'text-ink-blue-7',
  source: {},
  name: 'items',
  label: 'All work items',
  icon: 'lucide-list-checks',
  to: link('items'),
  active: ['items', 'item'].includes(route.name) && !route.query.view,
}))

const viewRow = (view, icon) => ({
  kind: 'view',
  color: 'text-ink-green-7',
  emoji: view.icon || null,
  source: view,
  name: view.name,
  label: view.title,
  icon,
  is_locked: view.is_locked,
  to: { name: 'items', params: { project: route.params.project }, query: { view: view.name } },
  active: route.query.view === view.name,
})
const pageRow = (page, label, icon, emoji) => ({
  kind: 'page',
  // lists are amber, pages violet: the sidebar reads at a glance
  color: page.page_kind === 'List' ? 'text-ink-amber-7' : 'text-ink-violet-7',
  source: page,
  name: page.name,
  parent: page.parent_page || '',
  depth: page.depth || 0,
  label,
  icon,
  emoji,
  is_locked: page.is_locked,
  to: { name: 'pages', params: { project: route.params.project, page: page.name } },
  active: route.params.page === page.name,
})

/** Pages as a tree, siblings in the project's order, flattened with a depth for indentation. */
const pageTree = computed(() => {
  const children = new Map()
  for (const page of byRank(ctx.pages)) {
    if (page.page_kind === 'List' && page.list_type === 'Tech BOM') continue // Tech BOM has its own group; other lists are documents
    const key = page.parent_page || ''
    children.set(key, [...(children.get(key) || []), page])
  }
  const out = []
  const walk = (parent, depth) => {
    for (const page of children.get(parent) || []) {
      out.push({ ...page, depth })
      if (depth < 5) walk(page.name, depth + 1)
    }
  }
  walk('', 0)
  return out
})

// datasheets are the project's own tables with documents; each one is a row, and Add datasheet opens the picker
const datasheets = ref([])
async function loadDatasheets() {
  try {
    datasheets.value = await api.datasheets(route.params.project)
  } catch (err) {
    fail(err)
  }
}
watch(() => route.fullPath, loadDatasheets, { immediate: true })
const datasheetRows = computed(() =>
  datasheets.value.map((s) => ({
    kind: 'datasheet',
    source: { owner: s.owner },
    is_locked: !!s.is_locked,
    name: s.name,
    parent: '',
    depth: 0,
    label: s.title,
    icon: s.icon?.startsWith('lucide-') ? s.icon : 'lucide-table-2',
    emoji: '',
    color: 'text-ink-gray-7',
    to: { name: 'datasheets', params: { project: route.params.project, name: s.name } },
    active: route.name === 'datasheets' && route.params.name === s.name,
  })),
)
const datasheetSection = computed(() => ({ key: 'datasheets', label: 'Datasheets', empty: 'No datasheets yet', newDatasheet: true, rows: datasheetRows.value }))

// the Pages core group: every page, in the project's order (a page's category is a template setting, not a group)
const pageSections = computed(() => [
  {
    key: 'pages',
    label: 'Pages',
    empty: ' ',
    newPage: true,
    rows: pageTree.value.map((p) => pageRow(p, p.title, PAGE_ICON[p.page_kind] || 'lucide-file-text', p.icon)),
  },
])
const CORE_GROUPS = ['lists', 'views', 'pages', 'datasheets']

// the four groups: work item lists, views, documents (pages and spreadsheets), Tech BOM
const sections = computed(() => [
  {
    key: 'lists',
    label: 'Work items',
    empty: 'Add a work item list with New work item',
    newList: true,
    rows: [allItemsRow.value, ...byRank(ctx.views.filter(isWorkList)).map((v) => viewRow(v, listIcon(v)))],
  },
  // saved views sit here, including one saved from a work item list; only New work item adds to Work items
  { key: 'views', label: 'Views', empty: 'Save a view from Work items', rows: byRank(ctx.views.filter((v) => !isWorkList(v))).map((v) => viewRow(v, isList(v) ? listIcon(v) : LAYOUT_ICON[v.layout])) },
  ...pageSections.value,
  datasheetSection.value,
])

// ── row menu: lock, delete — each asks first ──────────────────────────────────
// the owner (or a manager) locks and unlocks; a locked row is deleted only by them
const canLock = (row) => row.source.owner === ctx.user || ctx.can.manage
function rowMenu(row) {
  if (!ctx.can.write || row.kind === 'items') return []
  const { kind, is_locked } = row
  const out = []
  if (kind === 'view' || kind === 'page' || kind === 'datasheet') out.push({ label: 'Rename', icon: 'lucide-pencil', onClick: () => openRowEdit(row) })
  if (canLock(row)) {
    out.push({ label: is_locked ? 'Unlock' : 'Lock', icon: is_locked ? 'lucide-lock-open' : 'lucide-lock', onClick: () => setLock(row, !is_locked) })
  }
  if (!is_locked || canLock(row)) out.push({ label: 'Delete', icon: 'lucide-trash-2', theme: 'red', onClick: () => remove(row) })
  return out
}

// one dialog for a view's, a page's or a group's name and icon
const editOpen = ref(false)
const editTarget = ref(null) // { kind: 'view' | 'page' | 'group', row?, group?, label, emoji }
const editTitle = ref('')
const editIcon = ref('')
function openEdit(target) {
  editTarget.value = target
  editTitle.value = target.label || ''
  editIcon.value = target.emoji || ''
  editOpen.value = true
}
function openRowEdit(row) {
  openEdit({ kind: row.kind, row, label: row.label, emoji: row.emoji })
}
async function saveEdit() {
  const t = editTarget.value
  const title = editTitle.value.trim()
  if (!t || !title) return
  try {
    if (t.kind === 'group') {
      const g = t.group
      await saveGroups(currentGroups().map((x) => (x.key === g.key ? { ...x, label: title, icon: editIcon.value || null } : x)), currentPlacement())
    } else if (t.kind === 'view') {
      await api.saveView({ name: t.row.name, title, icon: editIcon.value })
      await loadProject(ctx.project.name)
    } else if (t.kind === 'datasheet') {
      if (title !== t.label) await api.setValue('Planner Datasheet', t.row.name, 'title', title)
      if ((editIcon.value || '') !== (t.emoji || '')) await api.setValue('Planner Datasheet', t.row.name, 'icon', editIcon.value || null)
      await loadDatasheets()
    } else {
      if (title !== t.label) await api.setValue('Planner Page', t.row.name, 'title', title)
      if ((editIcon.value || '') !== (t.emoji || '')) await api.setValue('Planner Page', t.row.name, 'icon', editIcon.value || null)
      await loadProject(ctx.project.name)
    }
    editOpen.value = false
  } catch (err) {
    fail(err)
  }
}

async function setLock(row, lock) {
  const what = row.kind === 'view' ? 'view' : row.kind === 'datasheet' ? 'datasheet' : 'page'
  const ok = await confirmAction(
    lock
      ? { title: `Lock "${row.label}"?`, message: `Others can still open the ${what}, but only you can change, unlock or delete it.`, action: 'Lock' }
      : { title: `Unlock "${row.label}"?`, message: `Everyone who can edit this project can change or delete the ${what} again.`, action: 'Unlock' },
  )
  if (!ok) return
  try {
    if (row.kind === 'view') await api.saveView({ name: row.name, is_locked: lock ? 1 : 0 })
    else if (row.kind === 'datasheet') await api.setValue('Planner Datasheet', row.name, 'is_locked', lock ? 1 : 0)
    else await api.setValue('Planner Page', row.name, 'is_locked', lock ? 1 : 0)
    if (row.kind === 'datasheet') await loadDatasheets()
    else await loadProject(ctx.project.name)
  } catch (err) {
    fail(err)
  }
}

async function removeDatasheet(row) {
  const ok = await confirmAction({ title: `Delete "${row.label}"?`, message: 'The datasheet and its lines will be deleted. This cannot be undone.', action: 'Delete', danger: true })
  if (!ok) return
  try {
    await api.remove('Planner Datasheet', row.name)
    await loadDatasheets()
    if (row.active) router.push(link('items'))
  } catch (err) {
    fail(err)
  }
}
async function remove(row) {
  if (row.kind === 'datasheet') return removeDatasheet(row)
  const page = row.kind === 'page'
  const children = page && ctx.pages.some((p) => p.parent_page === row.name)
  const ok = await confirmAction({
    title: `Delete "${row.label}"?`,
    message: page
      ? `The page${row.source.page_kind === 'List' ? ' and all its list lines' : ''} will be deleted.${children ? ' Its sub-pages move up one level.' : ''} This cannot be undone.`
      : 'The view will be deleted. Its work items stay.',
    action: 'Delete',
    danger: true,
  })
  if (!ok) return
  try {
    await api.remove(page ? 'Planner Page' : 'Planner View', row.name)
    await loadProject(ctx.project.name)
    if (row.active) router.push(link(page ? 'pages' : 'items'))
  } catch (err) {
    fail(err)
  }
}

// ── drag to reorder ───────────────────────────────────────────────────────────
const dragging = ref(null) // { section, name, parent }
const over = ref(null)
function startDrag(section, row, event) {
  if (!ctx.can.write) return
  dragging.value = { section, name: row.name, parent: row.parent }
  event.dataTransfer.effectAllowed = 'move'
  event.dataTransfer.setData('text/plain', row.label)
  const el = event.target.closest('[data-row]') // drag the whole row, not just the grip
  if (el) event.dataTransfer.setDragImage(el, 16, el.offsetHeight / 2)
}
const shownNames = computed(() => sections.value.flatMap((s) => s.rows.map((r) => r.name)))
// dropped below the target when moving down, above it when moving up
const dropBelow = (row) => shownNames.value.indexOf(dragging.value?.name) < shownNames.value.indexOf(row.name)
const canDrop = (section, row) => dragging.value && dragging.value.section === section && dragging.value.parent === row.parent && dragging.value.name !== row.name

async function drop(target) {
  const moved = dragging.value?.name
  dragging.value = over.value = null
  if (!moved || moved === target.name) return
  // the whole sidebar in its shown order, with the moved row put where it was dropped
  const names = [...shownNames.value]
  const from = names.indexOf(moved)
  names.splice(from, 1)
  const to = names.indexOf(target.name)
  names.splice(from <= to ? to + 1 : to, 0, moved)
  ctx.sidebar = { ...(ctx.sidebar || {}), order: names }
  try {
    await api.setSidebarOrder(ctx.project.name, names)
  } catch (err) {
    fail(err)
  }
}

// ── add to project: the parts the project doesn't have (views come from their templates) ──
</script>
