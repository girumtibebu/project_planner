<template>
  <div class="relative flex h-full w-full items-center">
    <input
      ref="input"
      v-bind="$attrs"
      :value="text"
      :disabled="disabled"
      :placeholder="placeholder"
      class="cell !pr-6"
      autocomplete="off"
      @input="onInput($event.target.value)"
      @focus="show"
      @click="show"
      @keydown="onKey"
      @blur="onBlur"
    />
    <!-- tells you this field picks from a list -->
    <span v-if="!disabled" class="pointer-events-none absolute right-2 size-3.5 text-ink-gray-5" :class="open ? 'lucide-chevron-up' : 'lucide-chevron-down'" />
    <!-- the list sits on the page, not in the grid, so the grid's scroll area cannot cut it off -->
    <Teleport to="body">
      <div
        v-if="open"
        class="fixed z-[2000] overflow-hidden rounded-lg border border-outline-gray-2 bg-surface-base text-sm shadow-xl"
        :style="{ top: `${box.top}px`, left: `${box.left}px`, minWidth: `${box.width}px` }"
        @mousedown.prevent
        @pointerdown.stop
      >
        <ul class="max-h-64 overflow-auto py-1">
          <li
            v-for="(o, i) in matches"
            :key="o.name"
            class="mx-1 cursor-pointer rounded-md px-2.5 py-1.5"
            :class="i === active ? 'bg-surface-gray-2' : ''"
            @click="pick(o.name)"
            @mousemove="active = i"
          >
            <div class="font-medium text-ink-gray-9">{{ o.name }}</div>
            <div v-if="o.item_name && o.item_name !== o.name" class="truncate text-xs text-ink-gray-5">{{ o.item_name }}</div>
          </li>
          <li v-if="!matches.length" class="px-3 py-2 text-ink-gray-5">No items found for this list</li>
        </ul>
        <div class="border-t border-outline-gray-1 p-1">
          <button class="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-ink-gray-7 hover:bg-surface-gray-2" @click="createItem">
            <span class="lucide-plus size-3.5" /> Create a new Item
          </button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
// An item cell: type to filter the company's items, pick from the dropdown, or keep typing a value.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

defineOptions({ inheritAttrs: false })
const props = defineProps({
  modelValue: { type: String, default: '' },
  options: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false },
  placeholder: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue', 'commit'])

const input = ref(null)
const text = ref(props.modelValue || '')
const open = ref(false)
const active = ref(0)
const box = ref({ top: 0, left: 0, width: 280 })

watch(
  () => props.modelValue,
  (v) => (text.value = v || ''),
)
watch(
  () => text.value,
  () => (active.value = 0),
)

const matches = computed(() => {
  if (!props.options.length) return []
  const q = text.value.trim().toLowerCase()
  return props.options
    .filter((o) => !q || o.name.toLowerCase().includes(q) || (o.item_name || '').toLowerCase().includes(q))
    .slice(0, 12)
})

// under the cell, on the page; the list is as wide as the cell, at least 280px
function place() {
  const r = input.value?.getBoundingClientRect()
  if (r) box.value = { top: r.bottom + 4, left: r.left - 8, width: Math.max(r.width + 16, 280) }
}
async function show() {
  if (input.value?.readOnly) return // the first click only selects; the second edits
  open.value = true
  place()
  await nextTick()
  active.value = 0
}
function onInput(value) {
  text.value = value
  show()
  emit('update:modelValue', value)
}

function pick(name) {
  text.value = name
  open.value = false
  emit('update:modelValue', name)
  emit('commit', name)
}

function onKey(event) {
  if (open.value && matches.value.length && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
    event.preventDefault()
    event.stopPropagation() // the grid's arrow keys move between cells, not inside the list
    const step = event.key === 'ArrowDown' ? 1 : -1
    active.value = (active.value + step + matches.value.length) % matches.value.length
  } else if (open.value && matches.value.length && event.key === 'Enter') {
    event.preventDefault()
    event.stopPropagation()
    pick(matches.value[active.value].name)
  } else if (event.key === 'Escape') {
    open.value = false
  }
}

// leaving the cell keeps what was typed, if it changed
function onBlur() {
  open.value = false
  const value = text.value.trim()
  if (value !== (props.modelValue || '').trim()) emit('commit', value)
}

// the Item form, in the desk (where items are made)
function createItem() {
  open.value = false
  window.open('/app/item/new', '_blank')
}

onMounted(() => {
  window.addEventListener('scroll', place, true)
  window.addEventListener('resize', place)
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', place, true)
  window.removeEventListener('resize', place)
})

defineExpose({ focus: () => input.value?.focus() })
</script>

<style scoped>
/* the grid's cell look, here too: the picker's input is a child component, so the grid's styles do not reach it */
.cell {
  height: 100%;
  width: 100%;
  min-width: 0;
  padding: 0 12px;
  background: transparent;
  font-size: 14px;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
  --tw-ring-shadow: 0 0 #0000 !important;
  --tw-ring-offset-shadow: 0 0 #0000 !important;
}
.cell:focus {
  background: rgba(0, 0, 0, 0.035) !important;
}
.cell::placeholder {
  color: #a3a3a3;
}
</style>
