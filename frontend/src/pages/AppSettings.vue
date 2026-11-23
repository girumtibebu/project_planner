<template>
  <!-- App-wide settings: the page categories and the tags templates use -->
  <div class="flex h-full min-h-0 flex-col">
    <header class="flex items-center gap-2 border-b border-outline-gray-1 px-4 py-2.5">
      <RouterLink :to="{ name: 'home' }" class="text-sm text-ink-gray-5 hover:text-ink-gray-8">← Home</RouterLink>
      <span class="text-ink-gray-4">/</span>
      <h1 class="text-sm font-semibold text-ink-gray-9">Settings</h1>
    </header>

    <div v-if="!lib" class="flex flex-1 items-center justify-center"><LoadingIndicator class="size-5" /></div>

    <div v-else class="mx-auto flex w-full max-w-3xl flex-col gap-8 overflow-y-auto p-6">
      <section class="flex flex-col gap-3">
        <div>
          <h2 class="text-sm font-semibold text-ink-gray-9">Page categories</h2>
          <p class="text-sm text-ink-gray-5">Groups for page templates. A category shows as a filter in the New page window.</p>
        </div>
        <div v-for="c in lib.page_categories" :key="c.name" class="flex flex-wrap items-center gap-2 border-b border-outline-gray-1 pb-3">
          <IconField v-model="c.icon" fallback="lucide-file-text" />
          <span class="w-40 truncate text-sm font-medium text-ink-gray-8">{{ c.name }}</span>
          <TextInput v-model="c.description" size="sm" placeholder="Description" class="min-w-48 flex-1" />
          <TextInput v-model="c.sort_order" type="number" size="sm" placeholder="Order" class="w-24" />
          <Button size="sm" variant="ghost" label="Save" @click="run(() => api.saveCategory(c), 'Category saved')" />
          <Button size="sm" variant="ghost" icon="lucide-trash-2" title="Delete" @click="removeCategory(c)" />
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <IconField v-model="newCat.icon" fallback="lucide-file-text" />
          <TextInput v-model="newCat.name" size="sm" placeholder="New category" class="w-48" />
          <TextInput v-model="newCat.description" size="sm" placeholder="Description" class="min-w-48 flex-1" />
          <Button size="sm" variant="solid" label="Add category" :disabled="!newCat.name.trim()" @click="addCategory" />
        </div>
      </section>

      <section class="flex flex-col gap-3 border-t border-outline-gray-1 pt-6">
        <div>
          <h2 class="text-sm font-semibold text-ink-gray-9">Template tags</h2>
          <p class="text-sm text-ink-gray-5">Tags let you group templates. Removing a tag takes it off every template that has it.</p>
        </div>
        <div class="flex flex-wrap gap-1.5">
          <span v-for="t in lib.tags" :key="t" class="inline-flex h-6 items-center gap-1 rounded-full border border-outline-gray-2 bg-surface-base ps-2 pe-1 text-xs text-ink-gray-8">
            {{ t }}
            <button type="button" class="rounded-full p-0.5 text-ink-gray-5 hover:bg-surface-gray-3 hover:text-ink-gray-8" :title="`Remove ${t}`" @click="removeTag(t)">
              <span class="lucide-x block size-3" />
            </button>
          </span>
          <p v-if="!lib.tags.length" class="text-sm text-ink-gray-5">No tags yet. Add them here or when you save a page as a template.</p>
        </div>
        <div class="flex gap-2">
          <TextInput v-model="newTag" size="sm" placeholder="New tag, then Enter" class="w-64" @keydown.enter.prevent="addTag" />
          <Button size="sm" variant="solid" label="Add tag" :disabled="!newTag.trim()" @click="addTag" />
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Button, LoadingIndicator, TextInput, toast } from 'frappe-ui'
import { api } from '../api'
import { confirmAction } from '../confirm'
import { fail } from '../store'
import IconField from '../components/IconField.vue'

const lib = ref(null)
const newCat = reactive({ name: '', icon: '', description: '' })
const newTag = ref('')

async function load() {
  try {
    lib.value = await api.library()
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

async function addCategory() {
  const name = newCat.name.trim()
  await run(() => api.saveCategory({ name, icon: newCat.icon, sort_order: lib.value.page_categories.length * 10, description: newCat.description }), 'Category added')
  Object.assign(newCat, { name: '', icon: '', description: '' })
}

async function removeCategory(c) {
  const ok = await confirmAction({ title: `Delete "${c.name}"?`, message: 'Templates in it stay, without a category.', action: 'Delete', danger: true })
  if (ok) await run(() => api.deleteCategory(c.name), 'Category deleted')
}

async function addTag() {
  const t = newTag.value.trim()
  if (!t) return
  await run(() => api.saveTemplateTags([...lib.value.tags, t]), 'Tag added')
  newTag.value = ''
}

async function removeTag(t) {
  const ok = await confirmAction({ title: `Remove the tag "${t}"?`, message: 'It is taken off every template that has it.', action: 'Remove', danger: true })
  if (ok) await run(() => api.saveTemplateTags(lib.value.tags.filter((x) => x !== t)), 'Tag removed')
}

onMounted(load)
</script>
