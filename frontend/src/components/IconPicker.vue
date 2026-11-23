<template>
  <!-- the Lucide icons of Frappe UI, with a colour for the icon; search narrows the grid -->
  <div class="flex flex-col gap-2">
    <TextInput v-model="query" size="sm" placeholder="Search icons" autofocus>
      <template #prefix><span class="lucide-search size-3.5 text-ink-gray-4" /></template>
    </TextInput>
    <div class="grid max-h-72 grid-cols-8 gap-0.5 overflow-y-auto overflow-x-hidden">
      <button
        v-for="name in shown"
        :key="name"
        type="button"
        class="flex size-8 items-center justify-center rounded hover:bg-surface-gray-2"
        :class="current.name === name && 'bg-surface-gray-3 ring-1 ring-outline-gray-3'"
        :title="name.replace('lucide-', '')"
        @click="pickIcon(name)"
      >
        <span :class="[name, current.name === name && current.color]" class="size-4 text-ink-gray-7" />
      </button>
      <p v-if="!shown.length" class="col-span-8 py-6 text-center text-sm text-ink-gray-5">No icons match "{{ query }}"</p>
      <p v-else-if="matches.length > LIMIT" class="col-span-8 py-1 text-center text-xs text-ink-gray-5">
        Showing {{ LIMIT }} of {{ matches.length }}. Search to find more.
      </p>
    </div>
    <div class="flex items-center gap-1.5 border-t border-outline-gray-1 pt-2">
      <span class="mr-1 text-xs text-ink-gray-5">Colour</span>
      <button
        v-for="c in ICON_COLORS"
        :key="c.label"
        type="button"
        :title="c.label"
        :disabled="!current.name"
        class="flex size-5 items-center justify-center rounded-full ring-1 ring-outline-gray-2 disabled:opacity-40"
        :class="[c.value || 'text-ink-gray-5', current.color === c.value && 'ring-2 ring-outline-gray-7']"
        @click="pickColor(c.value)"
      >
        <span class="block size-3 rounded-full bg-current" />
      </button>
    </div>
    <div class="flex items-center justify-between">
      <Button variant="ghost" size="sm" label="No icon" @click="emit('update:modelValue', '')" />
      <Button variant="ghost" size="sm" label="Clear search" :disabled="!query" @click="query = ''" />
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button, TextInput } from 'frappe-ui'
import { joinIcon, splitIcon } from '../icons'
import { ICON_COLORS, LUCIDE_ICONS } from '../iconList'

const props = defineProps({ modelValue: { type: String, default: '' } })
const emit = defineEmits(['update:modelValue'])

const LIMIT = 120 // drawing every icon at once is slow; search narrows the rest
const query = ref('')
const current = computed(() => splitIcon(props.modelValue))
// "map pin" and "map-pin" both find lucide-map-pin
const matches = computed(() => {
  const q = query.value.trim().toLowerCase().replace(/\s+/g, '-')
  return q ? LUCIDE_ICONS.filter((name) => name.includes(q)) : LUCIDE_ICONS
})
const shown = computed(() => matches.value.slice(0, LIMIT))

// a picked icon keeps the colour already chosen
function pickIcon(name) {
  emit('update:modelValue', joinIcon(name, current.value.color))
}
function pickColor(color) {
  if (current.value.name) emit('update:modelValue', joinIcon(current.value.name, color))
}
</script>
