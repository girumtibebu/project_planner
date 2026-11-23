<template>
  <div class="flex flex-wrap items-center gap-1.5">
  <Popover align="start">
    <template #trigger>
      <Button size="sm" icon-left="lucide-list-filter">
        Filters<span v-if="modelValue.length" class="ml-1 rounded bg-surface-gray-3 px-1 text-xs">{{ modelValue.length }}</span>
      </Button>
    </template>
    <template #default>
      <div class="w-[30rem] p-3">
        <div v-if="!rows.length" class="mb-2 text-sm text-ink-gray-5">No filters. All work items of the project are shown.</div>
        <div v-for="(row, i) in rows" :key="i" class="mb-2 flex items-center gap-2">
          <Select
            :model-value="row.attribute"
            :options="attrs"
            size="sm"
            class="w-32"
            @update:model-value="(v) => ((row.attribute = v), resetRow(row))"
          />
          <Select v-model="row.operator" :options="attr(row).ops" size="sm" class="w-28" />
          <div class="min-w-0 flex-1">
            <Picker
              v-if="attr(row).options && row.operator !== 'is'"
              v-model="row.value"
              :options="attr(row).options()"
              :multiple="attr(row).multiple"
              :label="attr(row).label"
            >
              <template #default="{ toggle }">
                <Button variant="subtle" class="w-full justify-start" :label="valueLabel(row) || 'Choose…'" @click="toggle" />
              </template>
            </Picker>
            <Select
              v-else-if="row.operator === 'is'"
              v-model="row.value"
              :options="[{ value: 'set', label: 'set' }, { value: 'not set', label: 'not set' }]"
              size="sm"
            />
            <!-- dates: relative choices keep a saved view correct over time -->
            <div v-else-if="attr(row).input === 'date'" class="flex gap-1">
              <Select
                class="min-w-0 flex-1"
                :model-value="String(row.value || '').startsWith('@') ? row.value : 'pick'"
                :options="[...DATE_TOKENS, { value: 'pick', label: 'Pick a date…' }]"
                size="sm"
                @update:model-value="(v) => (row.value = v === 'pick' ? '' : v)"
              />
              <DatePicker v-if="!String(row.value || '').startsWith('@')" v-model="row.value" class="w-36" />
            </div>
            <TextInput v-else v-model="row.value" size="sm" />
          </div>
          <Button variant="ghost" icon="lucide-x" @click="rows.splice(i, 1)" />
        </div>
        <div class="flex items-center justify-between border-t border-outline-gray-1 pt-2">
          <Button size="sm" variant="ghost" icon-left="lucide-plus" label="Add filter" @click="addRow" />
          <div class="flex gap-2">
            <Button size="sm" label="Clear" @click="rows = []; apply()" />
            <Button size="sm" variant="solid" label="Apply" @click="apply" />
          </div>
        </div>
      </div>
    </template>
  </Popover>
  <!-- each active filter as a removable pill, as in Frappe's list view -->
  <button
    v-for="(pill, i) in pills"
    :key="i"
    class="inline-flex h-7 items-center gap-1 rounded border border-outline-gray-2 bg-surface-white px-2 text-xs text-ink-gray-8 hover:bg-surface-gray-2"
    title="Remove filter"
    @click="removePill(i)"
  >
    <span class="text-ink-gray-5">{{ pill.label }}</span>
    <span>{{ pill.operator }}</span>
    <span class="font-medium">{{ pill.value }}</span>
    <span class="lucide-x size-3 text-ink-gray-5" />
  </button>
  </div>
</template>

<script setup>
import { DatePicker, Select, TextInput } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
import { Button, Popover } from 'frappe-ui'
import Picker from './Picker.vue'
import { ctx, memberName } from '../store'
import { PRIORITIES, STATE_GROUPS } from '../utils'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  typeName: { type: String, default: '' }, // the one type in view: its own properties can be filtered on
})
const emit = defineEmits(['update:modelValue'])

const IS = [{ value: 'in', label: 'is' }, { value: 'not in', label: 'is not' }]
const members = () => [{ value: '@me', label: 'Me' }, ...ctx.members.map((m) => ({ value: m.name, label: m.full_name || m.name }))]
const DATE_TOKENS = [
  { value: '@today', label: 'Today' },
  { value: '@tomorrow', label: 'Tomorrow' },
  { value: '@week_start', label: 'Start of this week' },
  { value: '@week_end', label: 'End of this week' },
  { value: '@month_start', label: 'Start of this month' },
  { value: '@month_end', label: 'End of this month' },
]
const DATE_OPS = [
  { value: '<', label: 'before' },
  { value: '>', label: 'after' },
  { value: 'is', label: 'is' },
]
const ATTRS = [
  { value: 'state', label: 'State', ops: IS, multiple: true, options: () => ctx.states.map((s) => ({ value: s.name, label: s.title })) },
  { value: 'state_group', label: 'State group', ops: IS, multiple: true, options: () => STATE_GROUPS.map((g) => ({ value: g, label: g })) },
  { value: 'priority', label: 'Priority', ops: IS, multiple: true, options: () => PRIORITIES.map((p) => ({ value: p, label: p })) },
  { value: 'assignee', label: 'Assignee', ops: [...IS, { value: 'is', label: 'is' }], options: members },
  { value: 'type', label: 'Type', ops: IS, multiple: true, options: () => ctx.types.map((t) => ({ value: t.name, label: t.name })) },
  { value: 'group', label: 'Category', ops: IS, multiple: true, options: () => ctx.groups.map((g) => ({ value: g.name, label: g.title })) },
  { value: 'label', label: 'Label', ops: [{ value: 'like', label: 'has' }, { value: 'not like', label: 'has not' }] },
  { value: 'due_date', label: 'Due date', ops: DATE_OPS, input: 'date' },
  { value: 'start_date', label: 'Start date', ops: DATE_OPS, input: 'date' },
  { value: 'milestone', label: 'Milestone', ops: [{ value: '=', label: 'is' }], options: () => [{ value: 1, label: 'Yes' }, { value: 0, label: 'No' }] },
  { value: 'created_by', label: 'Created by', ops: [{ value: '=', label: 'is' }, { value: '!=', label: 'is not' }], options: members },
]
const rows = ref([])
watch(
  () => props.modelValue,
  (filters) => (rows.value = filters.map(([attribute, operator, value]) => ({ attribute, operator, value }))),
  { immediate: true },
)

// a type's own properties, when one type is in view; a row already filtering on one keeps it in the list
const optionsOf = (p) => (p.options || '').split('\n').filter(Boolean).map((o) => ({ value: o, label: o }))
function propertyAttr(p) {
  const base = { value: p.fieldname, label: p.label }
  switch (p.property_type) {
    case 'Dropdown':
      return { ...base, ops: IS, multiple: true, options: () => optionsOf(p) }
    case 'Member':
      return { ...base, ops: IS, multiple: true, options: members }
    case 'Checkbox':
      return { ...base, ops: [{ value: '=', label: 'is' }], options: () => [{ value: 1, label: 'Yes' }, { value: 0, label: 'No' }] }
    case 'Date':
      return { ...base, ops: DATE_OPS, input: 'date' }
    case 'Number':
      return { ...base, ops: [{ value: '=', label: 'is' }, { value: '>', label: 'more than' }, { value: '<', label: 'less than' }] }
    default: // text, tags, URL
      return { ...base, ops: [{ value: 'like', label: 'has' }, { value: 'not like', label: 'has not' }] }
  }
}
const propertyAttrs = computed(() => {
  const names = new Set(ctx.properties.filter((p) => p.task_type === props.typeName).map((p) => p.fieldname))
  rows.value.forEach((row) => names.add(row.attribute))
  return ctx.properties.filter((p) => names.has(p.fieldname)).map(propertyAttr)
})
const attrs = computed(() => [...ATTRS, ...propertyAttrs.value])
const attr = (row) => attrs.value.find((a) => a.value === row.attribute) || ATTRS[0]

// the active filters as readable pills
const pills = computed(() =>
  props.modelValue.map(([attribute, operator, value]) => {
    const a = attrs.value.find((x) => x.value === attribute) || { label: attribute, ops: [] }
    const options = a.options?.() || DATE_TOKENS
    const text = (v) => options.find((o) => o.value === v)?.label ?? memberName(v) ?? String(v)
    return {
      label: a.label,
      operator: a.ops?.find((o) => o.value === operator)?.label || operator,
      value: [].concat(value).map(text).join(', '),
    }
  }),
)
const removePill = (i) => emit('update:modelValue', props.modelValue.filter((_, j) => j !== i))

function resetRow(row) {
  row.operator = attr(row).ops[0].value
  row.value = attr(row).multiple ? [] : null
}

function addRow() {
  const row = { attribute: 'state' }
  resetRow(row)
  rows.value.push(row)
}

function valueLabel(row) {
  const options = attr(row).options?.() || []
  const values = [].concat(row.value ?? [])
  return values.map((v) => options.find((o) => o.value === v)?.label || memberName(v)).join(', ')
}

function apply() {
  const filters = rows.value
    .filter((r) => r.value !== null && r.value !== '' && !(Array.isArray(r.value) && !r.value.length))
    .map((r) => {
      let value = r.value
      // single-choice attributes use = / != on the server
      if (!attr(r).multiple && Array.isArray(value)) value = value[0]
      let operator = r.operator
      if (!attr(r).multiple && operator === 'in') operator = '='
      if (!attr(r).multiple && operator === 'not in') operator = '!='
      return [r.attribute, operator, value]
    })
  emit('update:modelValue', filters)
}
</script>

<style scoped>
.ctl {
  @apply h-7 rounded border-0 bg-surface-gray-2 px-2 py-0 text-sm text-ink-gray-8 focus:ring-1 focus:ring-outline-gray-3;
}
</style>
