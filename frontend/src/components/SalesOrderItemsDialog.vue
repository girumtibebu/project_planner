<template>
  <Dialog :model-value="modelValue" :options="{ title: 'Load items from sales order', size: 'xl', actions: [{ label: 'Add to list', variant: 'solid', disabled: !selected.length || saving, onClick: add }] }" @update:model-value="(v) => emit('update:modelValue', v)">
    <div v-if="loading" class="py-6 text-center text-sm text-ink-gray-5">Loading the sales order…</div>
    <div v-else-if="!so" class="py-6 text-center text-sm text-ink-gray-5">This project has no sales order. Make the project from one to load its items.</div>
    <div v-else class="flex flex-col gap-2">
      <div class="mb-1 text-sm text-ink-gray-5">From {{ so }}. Pick the items and the quantities to put on this list.</div>
      <div v-for="row in rows" :key="row.item_code" class="flex items-center gap-3 rounded-md px-2 py-1.5 hover:bg-surface-gray-1">
        <label class="flex min-w-0 flex-1 cursor-pointer items-center gap-2.5 text-sm">
          <input v-model="row.on" type="checkbox" class="size-4 shrink-0 cursor-pointer rounded accent-gray-900" />
          <span class="font-medium text-ink-gray-8">{{ row.item_code }}</span>
          <span class="truncate text-ink-gray-5">{{ row.item_name }}</span>
        </label>
        <input v-model.number="row.qty" type="number" min="0" step="any" class="h-7 w-24 rounded border border-outline-gray-2 bg-surface-white px-2 text-right text-sm" />
        <span class="w-12 text-sm text-ink-gray-5">{{ row.uom }}</span>
      </div>
    </div>
  </Dialog>
</template>

<script setup>
// Loads the sales order items of a project into an item list or datasheet as lines (the company's items only).
import { computed, ref, watch } from 'vue'
import { Dialog, toast } from 'frappe-ui'
import { api } from '../api'
import { fail } from '../store'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  owner: { type: Object, required: true }, // { page } or { datasheet }
})
const emit = defineEmits(['update:modelValue', 'added'])

const loading = ref(false)
const saving = ref(false)
const so = ref(null)
const rows = ref([])
const selected = computed(() => rows.value.filter((r) => r.on && r.qty > 0))

watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return
    loading.value = true
    try {
      const res = await api.salesOrderItems(props.owner)
      so.value = res.sales_order
      rows.value = res.items.map((i) => ({ ...i, on: true }))
    } catch (err) {
      fail(err)
    } finally {
      loading.value = false
    }
  },
)

async function add() {
  saving.value = true
  try {
    const picked = selected.value.map((r) => ({ item: r.item_code, qty: r.qty, uom: r.uom }))
    const res = await api.loadSalesOrderItems(props.owner, picked)
    toast.success(`${res.added} item${res.added === 1 ? '' : 's'} added`)
    emit('added')
    emit('update:modelValue', false)
  } catch (err) {
    fail(err)
  } finally {
    saving.value = false
  }
}
</script>
