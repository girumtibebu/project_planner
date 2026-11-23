<template>
  <!-- tags as chips. One value is one chip (click it to change). Several values sit side by side, each with an x
       to remove it, and a + to add more. The value is saved as text: one choice per line. -->
  <div class="flex min-w-0 flex-wrap items-center gap-1.5" @click.stop>
    <template v-if="!multiple">
      <Dropdown v-if="!disabled" :options="singleOptions" placement="left">
        <button type="button" :class="chipClass(!current)">{{ currentLabel || 'Empty' }}</button>
      </Dropdown>
      <span v-else :class="chipClass(!current)">{{ currentLabel || 'Empty' }}</span>
    </template>

    <template v-else>
      <span v-for="v in values" :key="v" class="inline-flex h-6 items-center gap-1 rounded-full border border-outline-gray-2 bg-surface-base pe-1 ps-2 text-xs text-ink-gray-8">
        {{ labelOf(v) }}
        <button v-if="!disabled" type="button" class="rounded-full p-0.5 text-ink-gray-5 hover:bg-surface-gray-3 hover:text-ink-gray-8" :title="`Remove ${labelOf(v)}`" @click.stop="remove(v)">
          <span class="lucide-x block size-3" />
        </button>
      </span>
      <Dropdown v-if="!disabled && addOptions.length" :options="addOptions" placement="left">
        <button type="button" class="inline-flex h-6 items-center gap-1 rounded-full border border-dashed border-outline-gray-3 px-2 text-xs text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8" title="Add a tag">
          <span class="lucide-plus size-3" />{{ values.length ? '' : 'Add tag' }}
        </button>
      </Dropdown>
      <span v-if="!values.length && disabled" class="text-sm text-ink-gray-4">Empty</span>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Dropdown } from 'frappe-ui'

const props = defineProps({
  modelValue: { type: String, default: '' },
  options: { type: Array, default: () => [] }, // strings, or { value, label }
  multiple: Boolean,
  disabled: Boolean,
})
const emit = defineEmits(['update:modelValue'])

const choices = computed(() => props.options.map((o) => (typeof o === 'string' ? { value: o, label: o } : o)))
const labelOf = (v) => choices.value.find((c) => c.value === v)?.label || v
const values = computed(() => (props.modelValue || '').split('\n').filter(Boolean))
const current = computed(() => props.modelValue || '')
const currentLabel = computed(() => (current.value ? labelOf(current.value) : ''))

const singleOptions = computed(() =>
  choices.value.map((c) => ({ label: c.label, onClick: () => emit('update:modelValue', c.value) })),
)
const addOptions = computed(() =>
  choices.value
    .filter((c) => !values.value.includes(c.value))
    .map((c) => ({ label: c.label, onClick: () => emit('update:modelValue', [...values.value, c.value].join('\n')) })),
)

function remove(v) {
  emit('update:modelValue', values.value.filter((x) => x !== v).join('\n'))
}
function chipClass(empty) {
  return [
    'inline-flex h-6 items-center rounded-full border px-2 text-xs',
    empty ? 'border-dashed border-outline-gray-3 text-ink-gray-4' : 'border-outline-gray-2 bg-surface-base text-ink-gray-8',
    'hover:bg-surface-gray-2',
  ]
}
</script>
