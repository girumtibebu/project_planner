<template>
  <!-- New work item: a card per work item template. Picking one makes a work item list of the project and opens it. -->
  <div class="h-full overflow-y-auto">
    <header class="flex h-12 items-center gap-2 border-b border-outline-gray-1 px-4">
      <span class="lucide-plus size-4 text-ink-gray-5" />
      <h1 class="text-base font-semibold text-ink-gray-9">New work item</h1>
    </header>
    <div class="mx-auto w-full max-w-3xl p-6">
      <p class="mb-4 text-sm text-ink-gray-5">Pick the kind of work item. It becomes a list in Work items, with its own columns and layout.</p>
      <div class="grid gap-3 md:grid-cols-2">
        <button class="tile" :disabled="!ctx.can.write || busy" @click="create(null)">
          <span class="lucide-file-plus size-6 text-ink-gray-7" />
          <span class="font-medium text-ink-gray-8">Blank</span>
          <span class="line-clamp-2 text-sm text-ink-gray-5">An empty work item list of the default kind.</span>
        </button>
        <button v-for="t in ctx.task_types || []" :key="t.name" class="tile" :disabled="!ctx.can.write || busy" @click="create(t.name)">
          <span :class="iconOf(t)" class="size-6 text-ink-gray-7" />
          <span class="font-medium text-ink-gray-8">{{ t.name }}</span>
          <span class="line-clamp-2 text-sm text-ink-gray-5">{{ t.description || 'Work items of this kind.' }}</span>
        </button>
      </div>
      <p v-if="!(ctx.task_types || []).length" class="text-sm text-ink-gray-5">No work item templates yet. Set them up in the Library.</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { ctx, fail, loadProject } from '../store'

const route = useRoute()
const router = useRouter()
const busy = ref(false)
const iconOf = (t) => ((t.ep_icon || '').startsWith('lucide-') ? t.ep_icon : `lucide-${t.ep_icon || 'list-todo'}`)

async function create(itemType) {
  busy.value = true
  try {
    const { view } = await api.createItemList(ctx.project.name, itemType)
    await loadProject(ctx.project.name)
    router.push({ name: 'items', params: { project: route.params.project }, query: { view } })
  } catch (err) {
    fail(err)
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.tile {
  @apply flex flex-col items-start gap-1.5 rounded-xl border border-outline-gray-2 p-4 text-left transition hover:border-outline-gray-4 hover:bg-surface-gray-1 disabled:opacity-50;
}
</style>
