<template>
  <div class="flex h-full min-h-0 flex-col">
    <!-- new item list: blank or from a list template, per list type -->
    <template v-if="!route.params.page && route.query.new === 'list'">
      <TemplateChooser
        v-for="t in shownListTypes"
        :key="t.name"
        :title="`New ${t.name}`"
        :icon="t.icon || 'lucide-package'"
        :cards="listCards(t)"
        :blank-title="`Blank ${t.short_name || t.name}`"
        blank-description="An empty list to fill in."
        :can-write="ctx.can.write"
        :can-delete="false"
        @blank="createList(null, t.name)"
        @pick="(k) => createList(k)"
      />
      <p class="mx-auto max-w-3xl px-6 pb-6 text-sm text-ink-gray-5">List templates and their starter lines are set up in the Library.</p>
    </template>

    <!-- new page: blank or from a template -->
    <template v-else-if="!route.params.page">
      <TemplateChooser
        title="New page"
        icon="lucide-file-plus"
        :cards="pageCards"
        blank-title="Blank page"
        blank-description="Notes, a run sheet or a call sheet from scratch."
        :can-write="ctx.can.write"
        :can-delete="false"
        @blank="create()"
        @pick="(k) => create(k)"
      />
    </template>

    <!-- one page, wiki style -->
    <template v-else-if="page">
      <header class="flex h-12 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-4">
        <Breadcrumbs :items="crumbs" />
        <div class="ml-auto flex items-center gap-3">
          <PresenceBar :scope="'page:' + page.name" />
          <span class="hidden text-xs text-ink-gray-4 md:inline">
            <template v-if="saving">Saving…</template>
            <template v-else>Edited {{ timeAgo(page.modified) }} by {{ memberName(page.modified_by) }}</template>
          </span>
          <Badge v-if="page.is_locked" label="Locked" theme="orange" size="sm" />
          <Button size="sm" :variant="historyOpen ? 'subtle' : 'ghost'" icon="lucide-history" title="History: who changed what" @click="toggleHistory" />
          <Button size="sm" variant="ghost" icon="lucide-share-2" title="Share" @click="shareOpen = true" />
          <Button size="sm" variant="ghost" icon="lucide-printer" title="Print" @click="print" />
          <Dropdown v-if="ctx.can.write" :options="menu"><Button size="sm" variant="ghost" icon="lucide-ellipsis" /></Dropdown>
        </div>
      </header>
      <ShareDialog v-model="shareOpen" />
      <SavePageTemplateDialog v-model="pageTemplateOpen" :page="page" />

      <TextEditor
        :key="page.name + '-' + editorKey"
        ref="textEditor"
        class="page-editor flex min-h-0 flex-1 flex-col"
        :extensions="EXTENSIONS"
        :content="page.content"
        :editable="!readOnly"
        editor-class="wiki-content prose prose-gray max-w-none"
        :placeholder="isList ? 'Write anything else for this list here. Only the working table is sent to the warehouse.' : 'Start writing. Markdown works: # heading, - list, [] checklist, > quote'"
        :fixed-menu="false"
        :bubble-menu="readOnly ? false : BUBBLE"
        :floating-menu="false"
        :mentions="mentions"
        :upload-args="{ doctype: 'Planner Page', docname: page.name, private: true }"
        @change="onContent"
      >
      <template #top="{ editor }">
        <EditorToolbar v-if="!readOnly" :editor="editor" />
      </template>
      <template #editor="{ editor }">
      <div class="flex min-h-0 flex-1">
      <div ref="scrollEl" class="relative min-h-0 min-w-0 flex-1 overflow-y-auto">
        <div class="mx-auto flex max-w-6xl gap-10 px-6">
          <article class="wiki mx-auto min-w-0 flex-1 py-12" :class="isList ? 'max-w-6xl' : 'max-w-3xl'">
            <!-- icon -->
            <IconField v-if="!readOnly" class="mb-3" size="lg" :model-value="page.icon" @update:model-value="setIcon" />
            <ItemIcon v-else :icon="page.icon || 'lucide-file-text'" class="mb-3 size-10" />

            <textarea
              v-model="page.title"
              rows="1"
              class="w-full resize-none border-0 bg-transparent p-0 text-4xl font-bold leading-tight tracking-tight text-ink-gray-9 placeholder:text-ink-gray-3 focus:ring-0"
              placeholder="Untitled"
              :disabled="readOnly"
              @input="grow"
              @change="saveField('title', page.title)"
              @keydown.enter.prevent="$event.target.blur()"
            />
            <div class="mb-8 mt-3 flex flex-wrap items-center gap-2 text-sm text-ink-gray-5">
              <span v-if="isList" class="inline-flex items-center gap-1 rounded-full border border-outline-gray-2 px-2.5 py-0.5 text-xs">
                <span class="lucide-package size-3.5" /> {{ page.list_type }}<template v-if="page.list_section"> · {{ page.list_section }}</template>
              </span>
              <Dropdown v-else-if="ctx.can.write" :options="kindOptions">
                <button class="inline-flex items-center gap-1 rounded-full border border-outline-gray-2 px-2.5 py-0.5 text-xs hover:bg-surface-gray-2">
                  <span :class="KIND_ICON[page.page_kind]" class="size-3.5" /> {{ page.page_kind }}
                </button>
              </Dropdown>
              <span v-if="!isList">{{ words }} words · {{ Math.max(1, Math.round(words / 200)) }} min read · v{{ page.version }}</span>
            </div>

            <ListGrid v-if="isList" :page="page" />
            <div class="relative">
              <DragHandle v-if="!readOnly" :editor="editor" class="block-handle" title="Drag to move this block">
                <span class="lucide-grip-vertical size-4" />
              </DragHandle>
              <EditorContent :editor="editor" />
            </div>

            <!-- sub-pages -->
            <section v-if="children.length || ctx.can.write" class="mt-16 border-t border-outline-gray-1 pt-6">
              <div class="mb-3 text-xs font-medium uppercase tracking-wide text-ink-gray-5">Sub-pages</div>
              <div class="grid gap-2 sm:grid-cols-2">
                <router-link
                  v-for="child in children"
                  :key="child.name"
                  :to="{ name: 'pages', params: { project: ctx.project.name, page: child.name } }"
                  class="flex items-center gap-2 rounded-lg border border-outline-gray-1 px-3 py-2.5 text-sm hover:border-outline-gray-3 hover:bg-surface-gray-1"
                >
                  <ItemIcon :icon="child.icon || 'lucide-file-text'" class="size-5 text-ink-gray-6" />
                  <span class="truncate text-ink-gray-8">{{ child.title }}</span>
                </router-link>
                <button
                  v-if="ctx.can.write"
                  class="flex items-center gap-2 rounded-lg border border-dashed border-outline-gray-2 px-3 py-2.5 text-sm text-ink-gray-5 hover:border-outline-gray-4 hover:text-ink-gray-8"
                  @click="create(null, page.name)"
                >
                  <span class="lucide-plus size-4" /> Add sub-page
                </button>
              </div>
            </section>
          </article>

          <!-- on this page: marks at the edge, the titles on hover -->
          <PageOutline :toc="toc" :active="active" :open="readOnly" @jump="jump" />

        </div>
        <TableControls v-if="!readOnly && scrollEl" :editor="editor" :container="scrollEl" />
      </div>
      <PageHistory v-if="historyOpen" :page="page.name" :stamp="String(page.modified)" @close="historyOpen = false" />
      </div>
      </template>
      </TextEditor>
    </template>
    <div v-else class="flex h-full items-center justify-center"><LoadingIndicator class="size-5" /></div>
  </div>
</template>

<script setup>
import TemplateChooser from '../components/TemplateChooser.vue'
import ShareDialog from '../components/ShareDialog.vue'
import SavePageTemplateDialog from '../components/SavePageTemplateDialog.vue'
const IconField = defineAsyncComponent(() => import('../components/IconField.vue'))
import ItemIcon from '../components/ItemIcon.vue'
import { isLucide } from '../icons'
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Badge, Breadcrumbs, Button, Dropdown, LoadingIndicator, Popover, TextEditor, toast } from 'frappe-ui'
import { EditorContent } from '@tiptap/vue-3'
import { DragHandle } from '@tiptap/extension-drag-handle-vue-3'
import { Markdown } from '@tiptap/markdown'
import { TableCellBackground } from '../editor/tableCells'
import ListGrid from '../components/ListGrid.vue'
import EditorToolbar from '../components/EditorToolbar.vue'
import PresenceBar from '../components/PresenceBar.vue'
import PageOutline from '../components/PageOutline.vue'
import TableControls from '../components/TableControls.vue'
import PageHistory from '../components/PageHistory.vue'
import { confirmAction } from '../confirm'
import { touchEdit } from '../live'
import { api } from '../api'
import { ctx, fail, loadProject, memberName } from '../store'
import { timeAgo } from '../utils'
import '../editor/wiki.css'

const route = useRoute()
const router = useRouter()
const templates = ref([])
const page = ref(null)
const saving = ref(false)
const shareOpen = ref(false)
const pageTemplateOpen = ref(false)
const tagsOf = (t) => (t.tags || '').split('\n').map((x) => x.trim()).filter(Boolean)
const pageCards = computed(() =>
  templates.value.map((t) => ({
    key: t.name,
    title: t.template_name,
    icon: t.kind === 'debrief' ? 'lucide-clipboard-check' : 'lucide-notebook-pen',
    description: t.description,
    category: t.page_category,
    tags: tagsOf(t),
    removable: !t.seeded, // the core templates the planner ships stay
  })),
)
const listCards = (t) =>
  t.templates.map((tpl) => ({
    key: tpl.name,
    title: tpl.name,
    icon: tpl.icon || t.icon || 'lucide-package',
    description: tpl.description || [tpl.department, tpl.lines ? `${tpl.lines} starter line${tpl.lines === 1 ? '' : 's'}` : 'No starter lines'].filter(Boolean).join(' · '),
    removable: true,
  }))
const templateByName = (key) => templates.value.find((t) => t.name === key) || listTypes.value.flatMap((t) => t.templates).find((t) => t.name === key)
const html = ref('')
const scrollEl = ref(null)
const active = ref(0)
const editorKey = ref(0) // bumps to show a version someone else saved

const KINDS = ['Notes', 'Brief', 'Debrief', 'Call Sheet', 'Run Sheet']
const KIND_ICON = {
  Notes: 'lucide-file-text',
  Brief: 'lucide-notebook-pen',
  Debrief: 'lucide-clipboard-check',
  'Call Sheet': 'lucide-phone-call',
  'Run Sheet': 'lucide-list-ordered',
}

const listTypes = ref([])
// the sidebar's New list row of a list type opens just that type's templates
const shownListTypes = computed(() => listTypes.value.filter((t) => !route.query.type || t.name === route.query.type))

onMounted(async () => {
  try {
    ;[templates.value, listTypes.value] = await Promise.all([api.pageTemplates(), api.listTemplates(ctx.project.name)])
  } catch (err) {
    fail(err)
  }
})

watch(
  () => route.params.page,
  async (name) => {
    if (page.value) flushContent()
    page.value = null
    if (!name) return
    try {
      page.value = await api.get('Planner Page', name)
      html.value = page.value.content || ''
      await nextTick()
      document.querySelectorAll('.wiki textarea').forEach((el) => grow({ target: el }))
    } catch (err) {
      fail(err)
    }
  },
  { immediate: true },
)

const readOnly = computed(() => !ctx.can.write || Boolean(page.value?.is_locked))
const isList = computed(() => page.value?.page_kind === 'List')

// cell colours for tables; Markdown so a page can be copied or downloaded as .md (pasting Markdown already works)
const EXTENSIONS = [TableCellBackground, Markdown]
const textEditor = ref(null)

function pageMarkdown() {
  const editor = textEditor.value?.editor
  return `# ${page.value.title}

${editor?.getMarkdown?.() || ''}`
}
async function copyMarkdown() {
  try {
    await navigator.clipboard.writeText(pageMarkdown())
    toast.success('Copied as Markdown')
  } catch (err) {
    fail(err)
  }
}
function downloadMarkdown() {
  const url = URL.createObjectURL(new Blob([pageMarkdown()], { type: 'text/markdown' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: `${(page.value.title || 'page').replace(/[\/:*?"<>|]+/g, '-')}.md` })
  a.click()
  URL.revokeObjectURL(url)
}

// a small menu on selected text; the menu bar is EditorToolbar
const BUBBLE = ['Bold', 'Italic', 'Strikethrough', 'Link', 'Separator', 'Bullet List', 'Task List']

// history panel stays open from page to page while the user wants it
const historyOpen = ref(
  (() => {
    try {
      return localStorage.getItem('planner.pageHistory') === '1'
    } catch {
      return false
    }
  })(),
)
function toggleHistory() {
  historyOpen.value = !historyOpen.value
  try {
    localStorage.setItem('planner.pageHistory', historyOpen.value ? '1' : '0')
  } catch {
    // private mode: not remembered
  }
}
const children = computed(() => ctx.pages.filter((p) => p.parent_page === page.value?.name))
const mentions = computed(() => ctx.members.map((m) => ({ label: m.full_name || m.name, value: m.name })))
const crumbs = computed(() => {
  const chain = []
  let current = page.value
  while (current) {
    chain.unshift({ label: `${current.icon && !isLucide(current.icon) ? current.icon + ' ' : ''}${current.title}`, route: { name: 'pages', params: { project: ctx.project.name, page: current.name } } })
    current = ctx.pages.find((p) => p.name === current.parent_page)
  }
  return [{ label: 'Pages', route: { name: 'pages', params: { project: ctx.project.name } } }, ...chain]
})

// headings and word count from the current HTML
const toc = computed(() => {
  const out = []
  const re = /<h([1-3])[^>]*>(.*?)<\/h\1>/gis
  let m
  while ((m = re.exec(html.value))) {
    // strip tags and decode entities (&amp; -> &)
    const text = new DOMParser().parseFromString(m[2], 'text/html').body.textContent.trim()
    if (text) out.push({ level: Number(m[1]), text })
  }
  return out
})
const words = computed(() => (html.value.replace(/<[^>]+>/g, ' ').match(/\S+/g) || []).length)

function headingEls() {
  return [...(scrollEl.value?.querySelectorAll('.ProseMirror h1, .ProseMirror h2, .ProseMirror h3') || [])].filter((el) => el.textContent.trim())
}
function jump(i) {
  headingEls()[i]?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
function onScroll() {
  const top = scrollEl.value?.getBoundingClientRect().top || 0
  let current = 0
  headingEls().forEach((el, i) => {
    if (el.getBoundingClientRect().top - top < 120) current = i
  })
  active.value = current
}
watch(scrollEl, (el, old) => {
  old?.removeEventListener('scroll', onScroll)
  el?.addEventListener('scroll', onScroll, { passive: true })
})
onBeforeUnmount(() => scrollEl.value?.removeEventListener('scroll', onScroll))

function grow(event) {
  const el = event.target
  el.style.height = 'auto'
  el.style.height = `${el.scrollHeight}px`
}

async function create(template = null, parent = null) {
  try {
    const doc = await api.createPage({ project: ctx.project.name, template, parent_page: parent })
    await loadProject(ctx.project.name)
    router.push({ name: 'pages', params: { project: ctx.project.name, page: doc.name } })
  } catch (err) {
    fail(err)
  }
}

async function reloadTemplates() {
  ;[templates.value, listTypes.value] = await Promise.all([api.pageTemplates(), api.listTemplates(ctx.project.name)])
}
async function removePageTemplate(t) {
  const ok = await confirmAction({ title: `Delete "${t.template_name}"?`, message: 'Pages made from it stay as they are.', action: 'Delete', danger: true })
  if (!ok) return
  try {
    await api.deletePageTemplate(t.name)
    await reloadTemplates()
  } catch (err) {
    fail(err)
  }
}
async function removeListTemplate(tpl) {
  const ok = await confirmAction({ title: `Delete "${tpl.name}"?`, message: 'Lists made from it stay as they are.', action: 'Delete', danger: true })
  if (!ok) return
  try {
    await api.deleteListTemplate(tpl.name)
    await reloadTemplates()
  } catch (err) {
    fail(err)
  }
}

async function createList(template, listType = null) {
  try {
    const { page: name } = await api.createList(ctx.project.name, template, listType)
    await loadProject(ctx.project.name)
    router.push({ name: 'pages', params: { project: ctx.project.name, page: name } })
  } catch (err) {
    fail(err)
  }
}

async function saveField(field, value) {
  touchEdit()
  saving.value = true
  try {
    const doc = await api.setValue('Planner Page', page.value.name, field, value)
    page.value.version = doc.version
    page.value.modified = doc.modified
    page.value.modified_by = doc.modified_by
    if (['title', 'is_locked', 'page_kind', 'icon'].includes(field)) loadProject(ctx.project.name)
  } catch (err) {
    fail(err)
  } finally {
    saving.value = false
  }
}

// typing is saved 0.9s after the last keystroke; leaving the page saves what is pending
let timer = null
let pending = null
function onContent(value) {
  touchEdit()
  html.value = value
  pending = value
  clearTimeout(timer)
  timer = setTimeout(flushContent, 900)
}
function flushContent() {
  clearTimeout(timer)
  timer = null
  const value = pending
  pending = null
  if (value !== null && page.value && value !== page.value.content) {
    page.value.content = value
    saveField('content', value)
  }
}
onBeforeUnmount(flushContent)

// someone else saved this page: show their version, unless this screen has typing not yet saved
watch(
  () => ctx.revision,
  async () => {
    if (!page.value || timer) return
    try {
      const fresh = await api.get('Planner Page', page.value.name)
      if (fresh.modified === page.value.modified) return
      page.value = fresh
      html.value = fresh.content || ''
      editorKey.value++
    } catch (err) {
      fail(err)
    }
  },
)

function setIcon(icon) {
  page.value.icon = icon
  saveField('icon', icon)
}

const kindOptions = computed(() =>
  KINDS.map((kind) => ({
    label: kind,
    icon: KIND_ICON[kind],
    onClick: () => {
      page.value.page_kind = kind
      saveField('page_kind', kind)
    },
  })),
)

// only the page's owner (or a manager) locks, unlocks or deletes a locked page
const isOwner = computed(() => page.value?.owner === ctx.user || ctx.can.manage)
const menu = computed(() => [
  { label: 'Add sub-page', icon: 'lucide-file-plus', onClick: () => create(null, page.value.name) },
  ...(ctx.can.manage ? [{ label: 'Save as page template', icon: 'lucide-library', onClick: () => (pageTemplateOpen.value = true) }] : []),
  { label: 'Copy as Markdown', icon: 'lucide-clipboard-copy', onClick: copyMarkdown },
  { label: 'Download as Markdown', icon: 'lucide-file-down', onClick: downloadMarkdown },
  ...(isOwner.value
    ? [
        {
          label: page.value?.is_locked ? 'Unlock page' : 'Lock page',
          icon: page.value?.is_locked ? 'lucide-lock-open' : 'lucide-lock',
          onClick: async () => {
            const lock = !page.value.is_locked
            const ok = await confirmAction(
              lock
                ? { title: `Lock "${page.value.title}"?`, message: 'Others can still read the page, but only you can change, unlock or delete it.', action: 'Lock' }
                : { title: `Unlock "${page.value.title}"?`, message: 'Everyone who can edit this project can change or delete the page again.', action: 'Unlock' },
            )
            if (!ok) return
            page.value.is_locked = lock ? 1 : 0
            saveField('is_locked', page.value.is_locked)
          },
        },
      ]
    : []),
  {
    hidden: page.value?.is_locked && !isOwner.value,
    label: 'Delete page',
    icon: 'lucide-trash-2',
    theme: 'red',
    onClick: async () => {
      const ok = await confirmAction({
        title: `Delete "${page.value.title}"?`,
        message: `The page${isList.value ? ' and all its list lines' : ''} will be deleted.${children.value.length ? ' Its sub-pages move up one level.' : ''} This cannot be undone.`,
        action: 'Delete',
        danger: true,
      })
      if (!ok) return
      try {
        await api.remove('Planner Page', page.value.name)
        await loadProject(ctx.project.name)
        router.push({ name: 'pages', params: { project: ctx.project.name } })
      } catch (err) {
        fail(err)
      }
    },
  },
].filter((option) => !option.hidden))

function print() {
  window.open(`/printview?doctype=Planner%20Page&name=${encodeURIComponent(page.value.name)}&trigger_print=1`, '_blank')
}
</script>

<style scoped>
.tile {
  @apply flex flex-col items-start gap-1.5 rounded-lg border border-outline-gray-2 p-4 text-left hover:border-outline-gray-4 hover:bg-surface-gray-1 disabled:opacity-50;
}
</style>

