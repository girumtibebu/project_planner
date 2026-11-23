<template>
  <div
    class="inline-flex h-7 items-center gap-1.5 rounded px-1.5 text-sm hover:bg-surface-gray-2"
    :class="[overdue ? 'text-ink-red-4' : value ? 'text-ink-gray-7' : 'text-ink-gray-4', disabled && 'pointer-events-none']"
    @click.stop
  >
    <span :class="icon" class="size-4 shrink-0" />
    <DatePicker
      :model-value="value ? dayKey(value) : ''"
      variant="ghost"
      size="sm"
      format="DD MMM YYYY"
      :placeholder="placeholder"
      :disabled="disabled"
      @update:model-value="onChange"
    />
  </div>
</template>

<script setup>
import { DatePicker } from 'frappe-ui'
import { dayKey, withDay } from '../utils'

const props = defineProps({
  value: { type: String, default: null },
  icon: { type: String, default: 'lucide-calendar' },
  placeholder: { type: String, default: 'Date' },
  overdue: Boolean,
  disabled: Boolean,
})
const emit = defineEmits(['change'])

function onChange(day) {
  emit('change', day ? withDay(day, props.value) : null)
}
</script>
