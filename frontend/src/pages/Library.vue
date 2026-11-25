<template>
  <!-- The library: every template, grouped by where it is used. Cards open their editor; deleting happens here only. -->
  <div class="flex h-full min-h-0 flex-col">
    <header class="flex flex-wrap items-center gap-3 border-b border-outline-gray-1 px-4 py-2.5">
      <RouterLink :to="{ name: 'home' }" class="text-sm text-ink-gray-5 hover:text-ink-gray-8">← Home</RouterLink>
      <span class="text-ink-gray-4">/</span>
      <h1 class="text-sm font-semibold text-ink-gray-9">Library</h1>
      <TabButtons v-model="tab" :buttons="TABS" class="ml-auto" />
    </header>

    <div v-if="!lib" class="flex flex-1 items-center justify-center"><LoadingIndicator class="size-5" /></div>

    <div v-else class="min-h-0 flex-1 overflow-y-auto">
      <TemplateChooser
        v-if="tab === 'pages'"
        title="Page templates"
        icon="lucide-file-text"
        :cards="pageCards"
        :show-blank="false"
        :can-write="true"
        :can-delete="ctx.can.manage"
        @pick="openPage"
        @remove="removePage"
      />
      <template v-else-if="tab === 'lists'">
        <TemplateChooser
          v-for="t in lib.list_types"
          :key="t.name"
          :title="t.name"
          :icon="t.icon || 'lucide-package'"
          :cards="listCards(t)"
          :show-blank="false"
          :can-write="true"
          :can-delete="ctx.can.manage"
          @pick="openList"
          @remove="removeList"
        />
        <p v-if="!lib.list_types.length" class="p-6 text-sm text-ink-gray-5">No list types yet.</p>
      </template>
      <TemplateChooser
        v-else
        title="Project templates"
        icon="lucide-folder-kanban"
        :cards="projectCards"
        :show-blank="false"
        :can-write="true"
        :can-delete="ctx.can.manage"
        @remove="removeProject"
      />
    </div>

    <!-- the editor of the chosen template -->
    <Dialog v-model="editOpen" :options="{ title: editTitle }">
      <template #body-content>
        <div v-if="editPage" class="flex flex-col gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <Select v-model="editPage.kind" :options="KINDS" size="sm" class="w-28" />
            <Select
              :model-value="editPage.page_category || ''"
              :options="categoryOptions"
              size="sm"
              class="w-48"
              @update:model-value="(v) => (editPage.page_category = v || null)"
            />
            <Checkbox :model-value="!!editPage.is_active" label="Active" @update:model-value="(v) => (editPage.is_active = v ? 1 : 0)" />
          </div>
          <TextInput v-model="editPage.description" size="sm" placeholder="Description, shown on the card" />
          <TextInput v-model="editPage.tags" size="sm" placeholder="Tags, one per line" />
          <Textarea v-model="editPage.content" :rows="12" placeholder="Page text" class="font-mono text-xs" />
        </div>

        <div v-else-if="editList" class="flex flex-col gap-5">
          <div class="flex flex-col gap-3">
            <div class="flex items-center gap-3">
              <IconField v-model="drafts[editList.list_type].icon" fallback="lucide-package" />
              <Checkbox v-model="drafts[editList.list_type].pickable" class="ml-auto" label="Warehouse picks from it" />
            </div>
            <TextInput v-model="drafts[editList.list_type].description" size="sm" placeholder="Description" />
          </div>
          <div class="flex flex-col gap-2">
            <div class="text-sm font-medium text-ink-gray-7">Columns, for every list of this type</div>
            <div v-for="(col, i) in drafts[editList.list_type].columns" :key="i" class="flex flex-wrap items-center gap-2">
              <TextInput v-model="col.label" size="sm" placeholder="Column name" class="w-44" />
              <Select v-model="col.field_type" :options="FIELD_TYPE_OPTIONS" size="sm" class="w-28" />
              <TextInput v-if="col.field_type === 'Select'" v-model="col.options" size="sm" placeholder="Choices, one per line" class="min-w-48 flex-1" />
              <Select v-model="col.filled_by" :options="FILLED_BY" size="sm" class="w-32" />
              <Button size="sm" variant="ghost" icon="lucide-x" title="Remove column" @click="drafts[editList.list_type].columns.splice(i, 1)" />
            </div>
            <div>
              <Button size="sm" variant="ghost" icon-left="lucide-plus" label="Add column" @click="drafts[editList.list_type].columns.push({ key: null, label: '', field_type: 'Text', options: '', filled_by: 'Tech team' })" />
            </div>
          </div>
          <div class="flex flex-col gap-2">
            <div class="text-sm font-medium text-ink-gray-7">Starter lines of "{{ editList.name }}"</div>
            <datalist id="template-item-options"><option v-for="i in templateItems" :key="i.name" :value="i.name">{{ i.item_name }}</option></datalist>
            <div class="flex flex-wrap gap-2">
              <TextInput v-model="templateDrafts[editList.name].department" size="sm" placeholder="Department" class="w-44" />
              <Select v-model="templateDrafts[editList.name].show_for_company" :options="companyOptions" size="sm" class="w-64" />
              <TextInput v-model="templateDrafts[editList.name].description" size="sm" placeholder="Description" class="min-w-56 flex-1" />
            </div>
            <div v-for="(line, i) in templateDrafts[editList.name].lines" :key="i" class="flex flex-wrap items-center gap-2">
              <input v-model="line.item" list="template-item-options" placeholder="Item" class="h-7 w-56 rounded border border-outline-gray-2 bg-surface-white px-2 text-sm" />
              <TextInput v-model="line.note" size="sm" placeholder="Note" class="min-w-40 flex-1" />
              <Select v-model="line.sourcing" :options="SOURCING" size="sm" class="w-28" />
              <template v-for="col in drafts[editList.list_type].columns.filter((c) => c.label)" :key="col.label">
                <Checkbox v-if="col.field_type === 'Check'" :model-value="!!line.extra[colKey(col)]" :label="col.label" @update:model-value="(v) => (line.extra[colKey(col)] = v ? 1 : 0)" />
                <Select
                  v-else-if="col.field_type === 'Select'"
                  v-model="line.extra[colKey(col)]"
                  :options="[{ value: '', label: col.label }, ...choicesOf(col).map((o) => ({ value: o, label: o }))]"
                  size="sm"
                  class="w-32"
                />
                <TextInput v-else v-model="line.extra[colKey(col)]" :type="inputType(col)" size="sm" :placeholder="col.label" class="w-32" />
              </template>
              <Button size="sm" variant="ghost" icon="lucide-x" title="Remove line" @click="templateDrafts[editList.name].lines.splice(i, 1)" />
            </div>
            <div>
              <Button size="sm" variant="ghost" icon-left="lucide-plus" label="Add starter line" @click="addLine(editList.name)" />
            </div>
          </div>
        </div>
      </template>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button label="Close" @click="editOpen = false" />
          <Button v-if="editPage" variant="solid" label="Save" @click="savePage" />
          <template v-if="editList">
            <Button variant="solid" label="Save type" @click="saveType" />
            <Button variant="solid" label="Save starter lines" @click="saveTemplate(editList.name)" />
          </template>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, onMounted, reactive, ref, watch } from 'vue'
import { Button, Checkbox, Dialog, LoadingIndicator, Select, TabButtons, TextInput, Textarea, toast } from 'frappe-ui'
import { api } from '../api'
import { confirmAction } from '../confirm'
import { ctx, fail } from '../store'
import TemplateChooser from '../components/TemplateChooser.vue'

const IconField = defineAsyncComponent(() => import('../components/IconField.vue'))

const TABS = [
  { label: 'Pages', value: 'pages' },
  { label: 'Lists', value: 'lists' },
  { label: 'Projects', value: 'projects' },
]
const FIELD_TYPE_OPTIONS = ['Text', 'Number', 'Select', 'Date', 'Check'].map((f) => ({ value: f, label: f }))
const FILLED_BY = [
  { value: 'Tech team', label: 'Tech team' },
  { value: 'Warehouse', label: 'Warehouse' },
]
const SOURCING = ['Internal', 'Vendor', 'Purchase'].map((v) => ({ value: v, label: v }))
const KINDS = [
  { value: 'brief', label: 'Brief' },
  { value: 'debrief', label: 'Debrief' },
]

const tab = ref('pages')
const lib = ref(null)
const drafts = reactive({}) // list type name -> editable copy
const templateDrafts = reactive({}) // list template name -> editable copy
const editOpen = ref(false)
const editKey = ref(null)
const editKind = ref(null) // 'page' | 'list'

const tagsOf = (t) => (t.tags || '').split('\n').map((x) => x.trim()).filter(Boolean)
const editPage = computed(() => (editKind.value === 'page' ? lib.value?.page_templates.find((p) => p.name === editKey.value) : null))
const editList = computed(() => (editKind.value === 'list' ? lib.value?.list_templates.find((t) => t.name === editKey.value) : null))
const editTitle = computed(() => editPage.value?.name || (editList.value ? `${editList.value.list_type}: ${editList.value.name}` : ''))
const categoryOptions = computed(() => [
  { value: '', label: 'No category' },
  ...(lib.value?.page_categories || []).map((c) => ({ value: c.name, label: c.name })),
])

const companyOptions = computed(() => [
  { value: '', label: 'Every company' },
  ...(lib.value?.companies || []).map((c) => ({ value: c, label: c })),
])

const pageCards = computed(() =>
  (lib.value?.page_templates || []).map((p) => ({
    key: p.name,
    title: p.name,
    icon: p.kind === 'debrief' ? 'lucide-clipboard-check' : 'lucide-notebook-pen',
    description: p.description,
    category: p.page_category,
    tags: tagsOf(p),
    removable: !p.seeded,
  })),
)
const projectCards = computed(() =>
  (lib.value?.project_templates || []).map((p) => ({
    key: p.name,
    title: p.name,
    icon: 'lucide-folder-kanban',
    description: [p.project_type, p.description].filter(Boolean).join(' · '),
    removable: true,
  })),
)
const listCards = (t) =>
  (lib.value?.list_templates || [])
    .filter((tpl) => tpl.list_type === t.name)
    .map((tpl) => ({
      key: tpl.name,
      title: tpl.name,
      icon: tpl.icon || t.icon || 'lucide-package',
      description: [tpl.department, tpl.show_for_company && `Only ${tpl.show_for_company}`, tpl.lines ? `${tpl.lines} starter line${tpl.lines === 1 ? '' : 's'}` : 'No starter lines'].filter(Boolean).join(' · '),
      removable: true,
    }))

// a column's key: the one the planner gave it; a new column gets its key from the label on the server
const colKey = (col) => col.key || (col.label || '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '')
const choicesOf = (col) => (col.options || '').split('\n').map((o) => o.trim()).filter(Boolean)
const inputType = (col) => ({ Number: 'number', Date: 'date' })[col.field_type] || 'text'

function copy(v) {
  return JSON.parse(JSON.stringify(v))
}

function fill(data) {
  lib.value = data
  for (const k of Object.keys(drafts)) delete drafts[k]
  for (const t of data.list_types) drafts[t.name] = copy({ ...t, pickable: Boolean(t.pickable) })
  for (const k of Object.keys(templateDrafts)) delete templateDrafts[k]
  for (const t of data.list_templates) {
    templateDrafts[t.name] = copy({ department: t.department || '', show_for_company: t.show_for_company || '', description: t.description || '', lines: t.lines.map((l) => ({ ...l, extra: l.extra || {} })) })
  }
}

async function load() {
  try {
    fill(await api.library())
  } catch (err) {
    fail(err)
  }
}

async function run(fn, message) {
  try {
    await fn()
    toast.success(message)
    await load()
  } catch (err) {
    fail(err)
  }
}

function openPage(key) {
  editKind.value = 'page'
  editKey.value = key
  editOpen.value = true
}
function openList(key) {
  editKind.value = 'list'
  editKey.value = key
  editOpen.value = true
}

async function savePage() {
  const p = editPage.value
  await run(() => api.savePageTemplate(p), 'Page template saved')
  editOpen.value = false
}
async function saveType() {
  const type = editList.value.list_type
  await run(() => api.saveListType(drafts[type]), 'List type saved')
}
async function saveTemplate(templateName) {
  const d = templateDrafts[templateName]
  const type = editList.value.list_type
  await run(() => api.saveListTemplate({ name: templateName, list_type: type, department: d.department, show_for_company: d.show_for_company, description: d.description, lines: d.lines }), 'Starter lines saved')
}
function addLine(templateName) {
  templateDrafts[templateName].lines.push({ item: '', note: '', sourcing: 'Internal', extra: {} })
}

async function removePage(key) {
  const ok = await confirmAction({ title: `Delete "${key}"?`, message: 'Pages made from it stay as they are.', action: 'Delete', danger: true })
  if (ok) await run(() => api.deletePageTemplate(key), 'Page template deleted')
}
async function removeList(key) {
  const ok = await confirmAction({ title: `Delete "${key}"?`, message: 'Lists made from it stay as they are.', action: 'Delete', danger: true })
  if (ok) await run(() => api.deleteListTemplate(key), 'Starter lines deleted')
}
async function removeProject(key) {
  const ok = await confirmAction({ title: `Delete "${key}"?`, message: 'The projects made from it stay as they are.', action: 'Delete', danger: true })
  if (ok) await run(() => api.deleteProjectTemplate(key), 'Project template deleted')
}

// starter items come from the template's company, when it is set to one
const templateItems = ref([])
watch(
  () => (editList.value ? templateDrafts[editList.value.name]?.show_for_company : null),
  async (company) => {
    templateItems.value = company ? (await api.itemOptions({ company })).items : []
  },
  { immediate: true },
)

watch(editOpen, (open) => {
  if (!open) {
    editKey.value = null
    editKind.value = null
  }
})
onMounted(load)
</script>
