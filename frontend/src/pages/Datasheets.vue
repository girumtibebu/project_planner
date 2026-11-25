<template>
  <div class="flex h-full min-h-0 flex-col">
    <header class="flex h-12 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-4">
      <span class="lucide-table-2 size-4 text-ink-gray-5" />
      <h1 class="truncate text-base font-semibold text-ink-gray-9">{{ sheet ? sheet.title : 'Datasheets' }}</h1>
      <span v-if="sheet?.list_type" class="inline-flex items-center gap-1 rounded-full border border-outline-gray-2 px-2 py-0.5 text-xs text-ink-gray-6">
        <span class="lucide-package size-3.5" /> {{ sheet.list_type }}
      </span>
      <router-link v-if="sheet" :to="link()" class="ml-auto text-sm text-ink-gray-5 hover:text-ink-gray-8">All datasheets</router-link>
    </header>

    <!-- one datasheet, laid out like a page: the table on top, the document with the full editor below -->
    <TextEditor
      v-if="sheet"
      :key="sheet.name"
      class="page-editor flex min-h-0 flex-1 flex-col"
      :extensions="EXTENSIONS"
      :content="content"
      :editable="canWrite"
      editor-class="wiki-content prose prose-gray max-w-none"
      placeholder="Write anything about this datasheet here. Markdown works: # heading, - list, [] checklist"
      :fixed-menu="false"
      :bubble-menu="canWrite ? BUBBLE : false"
      :floating-menu="false"
      :upload-args="{ doctype: 'Planner Datasheet', docname: sheet.name, private: true }"
      @change="onContent"
    >
      <template #top="{ editor }">
        <EditorToolbar v-if="canWrite" :editor="editor" />
      </template>
      <template #editor="{ editor }">
        <div ref="scrollEl" class="relative min-h-0 min-w-0 flex-1 overflow-y-auto">
          <div class="mx-auto max-w-6xl px-6">
            <article class="wiki mx-auto min-w-0 py-12">
              <ItemIcon :icon="sheet.icon || 'lucide-table-2'" class="mb-3 size-10" />
              <h2 class="mt-3 text-4xl font-bold leading-tight tracking-tight text-ink-gray-9">{{ sheet.title }}</h2>
              <div class="mb-8 mt-3 flex flex-wrap items-center gap-2 text-sm text-ink-gray-5">
                <span v-if="sheet.list_type" class="inline-flex items-center gap-1 rounded-full border border-outline-gray-2 px-2.5 py-0.5 text-xs">
                  <span class="lucide-package size-3.5" /> {{ sheet.list_type }}
                </span>
              </div>

              <template v-if="sheet.source === 'Own table'">
                <!-- the table: its own rows, sent to the warehouse from here when its type is picked from there -->
                <ListGrid v-if="sheet.list_type" :page="gridOwner" />
                <!-- an empty datasheet offers to create its table -->
                <div v-else class="mb-8 flex max-w-md flex-col gap-2 rounded-lg border border-dashed border-outline-gray-2 p-4">
                  <span class="text-sm font-medium text-ink-gray-8">No table yet</span>
                  <span class="text-sm text-ink-gray-5">Choose the columns for this datasheet, such as Tech BOM, and its table appears here.</span>
                  <div v-if="canWrite" class="flex items-center gap-2">
                    <Select v-model="tableType" :options="listTypeOptions" size="sm" placeholder="Choose columns" class="flex-1" />
                    <Button variant="solid" size="sm" label="Create table" :disabled="!tableType" @click="createTable" />
                  </div>
                </div>
              </template>
              <div v-else class="mb-8">
                <p v-if="!taskRows.length" class="text-sm text-ink-gray-5">Nothing matches this datasheet yet.</p>
                <table v-else class="w-full border-collapse text-sm">
                  <thead>
                    <tr>
                      <th v-for="col in taskColumns" :key="col" class="border-b border-outline-gray-2 px-2 py-1.5 text-left font-medium text-ink-gray-6">
                        {{ col.replace(/_/g, ' ') }}
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, i) in taskRows" :key="i" class="hover:bg-surface-gray-1">
                      <td v-for="col in taskColumns" :key="col" class="border-b border-outline-gray-1 px-2 py-1.5 text-ink-gray-8">{{ row[col] ?? '' }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <!-- the document below the table -->
              <div class="relative">
                <DragHandle v-if="canWrite" :editor="editor" class="block-handle" title="Drag to move this block">
                  <span class="lucide-grip-vertical size-4" />
                </DragHandle>
                <EditorContent :editor="editor" />
              </div>
            </article>
          </div>
          <TableControls v-if="canWrite && scrollEl" :editor="editor" :container="scrollEl" />
        </div>
      </template>
    </TextEditor>

    <!-- the datasheets of the project, and the picker for a new one -->
    <div v-else class="flex min-h-0 flex-1 flex-col overflow-auto">
      <TemplateChooser
        title="New datasheet"
        icon="lucide-table-2"
        :cards="templateCards"
        blank-title="Blank datasheet"
        blank-description="An empty datasheet. Add a table when you need one."
        :can-write="canWrite"
        :can-delete="false"
        @blank="createBlank"
        @pick="createFromTemplate"
      />
    </div>
  </div>
</template>

<script setup>
import { Button, Select, TextEditor, toast } from 'frappe-ui'
import { EditorContent } from '@tiptap/vue-3'
import { DragHandle } from '@tiptap/extension-drag-handle-vue-3'
import { Markdown } from '@tiptap/markdown'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ListGrid from '../components/ListGrid.vue'
import EditorToolbar from '../components/EditorToolbar.vue'
import ItemIcon from '../components/ItemIcon.vue'
import TableControls from '../components/TableControls.vue'
import TemplateChooser from '../components/TemplateChooser.vue'
import { TableCellBackground } from '../editor/tableCells'
import '../editor/wiki.css'
import { api } from '../api'
import { ctx, fail } from '../store'

// the same editor as a page: cell colours for tables, and Markdown in and out
const EXTENSIONS = [TableCellBackground, Markdown]
// the menu on selected text, as on a page
const BUBBLE = ['Bold', 'Italic', 'Strikethrough', 'Link', 'Separator', 'Bullet List', 'Task List']

const route = useRoute()
const router = useRouter()
const sheet = ref(null)
const taskRows = ref([])
const taskColumns = ref([])
const content = ref('')
const listTypes = ref([])
const templateCards = ref([])
const tableType = ref('')
const scrollEl = ref(null)
const canWrite = computed(() => ctx.can.write)
const listTypeOptions = computed(() => listTypes.value.map((t) => ({ value: t.name, label: t.name })))

const link = (name) => ({ name: 'datasheets', params: { project: route.params.project, ...(name ? { name } : {}) } })
// the table takes the datasheet as its owner: its lines are the datasheet's own
const gridOwner = computed(() => ({ name: sheet.value.name, title: sheet.value.title, list_type: sheet.value.list_type, datasheet: true }))

async function load() {
  try {
    if (route.params.name) {
      listTypes.value = (await api.listTemplates(route.params.project)).map((t) => ({ name: t.name }))
      sheet.value = await api.get('Planner Datasheet', route.params.name)
      content.value = sheet.value.content || ''
      if (sheet.value.source === 'Task') {
        const data = await api.datasheetRows(route.params.name)
        taskColumns.value = data.columns
        taskRows.value = data.rows
      }
    } else {
      sheet.value = null
      const types = await api.listTemplates(route.params.project)
      listTypes.value = types.map((t) => ({ name: t.name }))
      // every equipment template, across list types, as one picker
      templateCards.value = types.flatMap((t) =>
        (t.templates || []).map((tpl) => ({
          key: tpl.name,
          title: tpl.name,
          icon: tpl.icon || t.icon || 'lucide-package',
          description: tpl.description || [tpl.department || t.name, tpl.lines ? `${tpl.lines} starter line${tpl.lines === 1 ? '' : 's'}` : 'No starter lines'].filter(Boolean).join(' · '),
        })),
      )
    }
  } catch (err) {
    fail(err)
  }
}

// the document saves itself a moment after the last change
let timer = null
function onContent(html) {
  if (html === content.value) return
  content.value = html
  clearTimeout(timer)
  timer = setTimeout(async () => {
    try {
      await api.setValue('Planner Datasheet', route.params.name, 'content', html)
    } catch (err) {
      fail(err)
    }
  }, 800)
}

async function createFromTemplate(key) {
  try {
    const name = await api.createDatasheetFromTemplate(route.params.project, key)
    toast.success('Datasheet created')
    router.push(link(name))
  } catch (err) {
    fail(err)
  }
}

async function createBlank() {
  try {
    const name = await api.createDatasheet({ project: route.params.project, title: 'Untitled datasheet', source: 'Own table' })
    router.push(link(name))
  } catch (err) {
    fail(err)
  }
}

async function createTable() {
  try {
    await api.setValue('Planner Datasheet', route.params.name, 'list_type', tableType.value)
    tableType.value = ''
    await load()
  } catch (err) {
    fail(err)
  }
}

onMounted(load)
watch(() => [route.params.project, route.params.name], load)
</script>
