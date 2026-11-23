<template>
  <!-- One picker for every "new" window: a title, filters by category and tag, and cards that scroll -->
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-4 p-6">
    <h1 class="flex items-center gap-2 text-base font-semibold text-ink-gray-9">
      <ItemIcon :icon="icon" class="size-4 text-ink-gray-5" />{{ title }}
    </h1>
    <div v-if="categoryOptions.length || tagOptions.length" class="grid gap-2 md:grid-cols-2">
      <Combobox v-if="categoryOptions.length" v-model="category" :options="categoryOptions" placeholder="Filter by category" />
      <Combobox v-if="tagOptions.length" v-model="tag" :options="tagOptions" placeholder="Filter by tag" />
    </div>
    <div class="grid max-h-[62vh] gap-3 overflow-y-auto pr-1 md:grid-cols-2">
      <template v-if="showBlank">
      <button type="button" class="tile" :disabled="!canWrite" @click="emit('blank')">
        <ItemIcon icon="lucide-file-text" class="size-7" />
        <span class="font-medium text-ink-gray-8">{{ blankTitle }}</span>
        <span class="text-sm text-ink-gray-5">{{ blankDescription }}</span>
      </button>
      </template>
      <div
        v-for="c in visible"
        :key="c.key"
        class="tile relative"
        :class="canWrite && 'cursor-pointer'"
        @click="canWrite && emit('pick', c.key)"
      >
        <ItemIcon :icon="c.icon || 'lucide-file-text'" class="size-7" />
        <span class="font-medium text-ink-gray-8">{{ c.title }}</span>
        <span class="line-clamp-2 text-sm text-ink-gray-5">{{ c.description }}</span>
        <Button
          v-if="canDelete && c.removable"
          class="absolute right-2 top-2"
          size="sm"
          variant="ghost"
          icon="lucide-trash-2"
          title="Delete template"
          @click.stop="emit('remove', c.key)"
        />
      </div>
      <p v-if="!visible.length" class="col-span-full py-6 text-center text-sm text-ink-gray-5">No templates match.</p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button, Combobox } from 'frappe-ui'
import ItemIcon from './ItemIcon.vue'

const props = defineProps({
  title: { type: String, default: '' },
  icon: { type: String, default: 'lucide-file-plus' },
  cards: { type: Array, default: () => [] }, // { key, title, icon, description, category, tags, removable }
  blankTitle: { type: String, default: 'Blank' },
  blankDescription: { type: String, default: '' },
  canWrite: Boolean,
  canDelete: Boolean,
  showBlank: { type: Boolean, default: true },
})
const emit = defineEmits(['blank', 'pick', 'remove'])

const category = ref('')
const tag = ref('')
const categoryOptions = computed(() => {
  const values = [...new Set(props.cards.map((c) => c.category).filter(Boolean))]
  return values.length ? [{ value: '', label: 'All categories' }, ...values.map((v) => ({ value: v, label: v }))] : []
})
const tagOptions = computed(() => {
  const values = [...new Set(props.cards.flatMap((c) => c.tags || []))]
  return values.length ? [{ value: '', label: 'All tags' }, ...values.map((v) => ({ value: v, label: v }))] : []
})
const visible = computed(() =>
  props.cards.filter((c) => (!category.value || c.category === category.value) && (!tag.value || (c.tags || []).includes(tag.value))),
)
</script>

<style scoped>
.tile {
  @apply flex flex-col items-start gap-1.5 rounded-lg border border-outline-gray-2 p-4 text-left hover:border-outline-gray-4 hover:bg-surface-gray-1 disabled:opacity-50;
}
</style>
