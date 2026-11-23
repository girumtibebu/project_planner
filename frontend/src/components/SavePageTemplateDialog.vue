<template>
  <!-- Keep this page as a page template: new pages start from it -->
  <Dialog :model-value="modelValue" :options="{ title: 'Save as page template' }" @update:model-value="(v) => emit('update:modelValue', v)">
    <template #body-content>
      <div class="flex flex-col gap-3">
        <TextInput v-model="name" size="sm" placeholder="Template name" @keydown.enter="save" />
        <TextInput v-model="description" size="sm" placeholder="Description, shown on the card" />
        <Combobox v-model="category" :options="categoryOptions" placeholder="Category" />
        <div class="flex flex-col gap-2">
          <div class="text-sm text-ink-gray-7">Tags</div>
          <div v-if="tags.length" class="flex flex-wrap gap-1.5">
            <span v-for="t in tags" :key="t" class="inline-flex h-6 items-center gap-1 rounded-full border border-outline-gray-2 bg-surface-base ps-2 pe-1 text-xs text-ink-gray-8">
              {{ t }}
              <button type="button" class="rounded-full p-0.5 text-ink-gray-5 hover:bg-surface-gray-3 hover:text-ink-gray-8" :title="`Remove ${t}`" @click="removeTag(t)">
                <span class="lucide-x block size-3" />
              </button>
            </span>
          </div>
          <TextInput v-model="newTag" size="sm" placeholder="Add a tag, then Enter" @keydown.enter.prevent="addTag" />
          <div v-if="suggestions.length" class="flex flex-wrap gap-1.5">
            <button
              v-for="t in suggestions"
              :key="t"
              type="button"
              class="rounded-full border border-dashed border-outline-gray-3 px-2 py-0.5 text-xs text-ink-gray-6 hover:bg-surface-gray-2"
              @click="addExisting(t)"
            >+ {{ t }}</button>
          </div>
        </div>
        <p class="text-sm text-ink-gray-5">The page's text becomes the template. New pages made from it start with that text.</p>
      </div>
    </template>
    <template #actions>
      <div class="flex justify-end gap-2">
        <Button label="Cancel" @click="emit('update:modelValue', false)" />
        <Button variant="solid" label="Save template" :disabled="!name.trim()" :loading="busy" @click="save" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, Combobox, Dialog, TextInput, toast } from 'frappe-ui'
import { api } from '../api'
import { fail } from '../store'

const props = defineProps({ modelValue: Boolean, page: { type: Object, default: null } })
const emit = defineEmits(['update:modelValue'])

const name = ref('')
const description = ref('')
const category = ref('')
const categoryOptions = ref([])
const tags = ref([])
const newTag = ref('')
const existingTags = ref([])
const busy = ref(false)

const suggestions = computed(() => existingTags.value.filter((t) => !tags.value.includes(t)))

watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return
    name.value = props.page?.title || ''
    description.value = props.page?.description || ''
    category.value = props.page?.page_category || ''
    tags.value = []
    newTag.value = ''
    try {
      const lib = await api.library()
      categoryOptions.value = [{ value: '', label: 'No category' }, ...lib.page_categories.map((c) => ({ value: c.name, label: c.name }))]
      existingTags.value = lib.tags || []
    } catch (err) {
      fail(err)
    }
  },
)

function addTag() {
  const t = newTag.value.trim()
  if (t && !tags.value.includes(t)) tags.value.push(t)
  newTag.value = ''
}
function addExisting(t) {
  if (!tags.value.includes(t)) tags.value.push(t)
}
function removeTag(t) {
  tags.value = tags.value.filter((x) => x !== t)
}

async function save() {
  if (!name.value.trim() || !props.page) return
  busy.value = true
  try {
    await api.savePageTemplate({
      name: name.value.trim(),
      kind: props.page.page_kind === 'Debrief' ? 'debrief' : 'brief',
      page_category: category.value || null,
      tags: tags.value,
      description: description.value.trim(),
      content: props.page.content || '',
      is_active: 1,
    })
    toast.success('Page template saved')
    emit('update:modelValue', false)
  } catch (err) {
    fail(err)
  } finally {
    busy.value = false
  }
}
</script>
