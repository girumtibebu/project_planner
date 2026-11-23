<template>
  <!-- an icon button: opens the icon grid in a small popover -->
  <Popover align="start">
    <template #trigger>
      <button
        type="button"
        class="flex shrink-0 items-center justify-center rounded-md border border-outline-gray-2 hover:bg-surface-gray-2"
        :class="size === 'lg' ? 'size-12' : 'size-8'"
        :title="modelValue ? 'Change icon' : 'Add icon'"
      >
        <ItemIcon :icon="modelValue || fallback" :class="size === 'lg' ? 'size-7' : 'size-4'" />
      </button>
    </template>
    <template #default="{ close }">
      <div class="w-80 p-3">
        <IconPicker :model-value="modelValue" @update:model-value="(v) => (emit('update:modelValue', v), close())" />
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { Popover } from 'frappe-ui'
import IconPicker from './IconPicker.vue'
import ItemIcon from './ItemIcon.vue'

defineProps({
  modelValue: { type: String, default: '' },
  fallback: { type: String, default: 'lucide-file-text' },
  size: { type: String, default: 'sm' },
})
const emit = defineEmits(['update:modelValue'])
</script>
