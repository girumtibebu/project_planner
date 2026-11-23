<template>
  <!-- Saved boards to start a project from, as cards; Blank first. A saved one can be deleted, asked on the card itself. -->
  <div class="grid gap-2 sm:grid-cols-3">
    <div v-for="t in cards" :key="t.name" class="group relative min-w-0">
      <div v-if="confirming === t.name" class="card card-on justify-between">
        <span class="text-xs text-ink-gray-8">Delete <b>{{ t.template_name }}</b>? Projects made from it keep their content.</span>
        <span class="flex gap-1.5">
          <Button size="sm" theme="red" variant="solid" label="Delete" :loading="deleting" @click="remove(t.name)" />
          <Button size="sm" label="Cancel" @click="confirming = null" />
        </span>
      </div>
      <button v-else class="card w-full" :class="modelValue === t.name && 'card-on'" @click="emit('update:modelValue', t.name)">
        <span class="flex w-full min-w-0 items-center gap-2 pr-5 font-medium text-ink-gray-9">
          <span :class="t.name ? 'lucide-layout-template' : 'lucide-file'" class="size-4 shrink-0 text-ink-gray-5" />
          <span class="min-w-0 truncate" :title="t.template_name">{{ t.template_name }}</span>
        </span>
        <span class="line-clamp-2 w-full text-xs text-ink-gray-5">{{ t.description || (t.name ? 'Saved board' : 'Start empty and add parts from the sidebar.') }}</span>
      </button>
      <button
        v-if="t.name && confirming !== t.name"
        class="absolute right-1.5 top-1.5 rounded p-1 text-ink-gray-4 opacity-0 hover:bg-surface-gray-3 hover:text-ink-red-4 focus:opacity-100 group-hover:opacity-100"
        :aria-label="`Delete template ${t.template_name}`"
        title="Delete template"
        @click="confirming = t.name"
      >
        <span class="lucide-trash-2 block size-3.5" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button } from 'frappe-ui'
import { api } from '../api'
import { fail } from '../store'

const props = defineProps({ modelValue: { type: String, default: '' }, templates: { type: Array, default: () => [] } })
const emit = defineEmits(['update:modelValue', 'deleted'])
const cards = computed(() => [{ name: '', template_name: 'Blank' }, ...props.templates])
const confirming = ref(null)
const deleting = ref(false)

async function remove(name) {
  deleting.value = true
  try {
    await api.deleteTemplate(name)
    if (props.modelValue === name) emit('update:modelValue', '')
    emit('deleted', name)
    confirming.value = null
  } catch (err) {
    fail(err)
  } finally {
    deleting.value = false
  }
}
</script>

<style scoped>
.card {
  @apply flex min-h-[4.5rem] min-w-0 flex-col items-start gap-1 overflow-hidden rounded-lg border border-outline-gray-2 p-3 text-left text-sm hover:border-outline-gray-4 hover:bg-surface-gray-1;
}
.card-on {
  @apply border-outline-gray-8 bg-surface-gray-2 ring-1 ring-outline-gray-8;
}
</style>
