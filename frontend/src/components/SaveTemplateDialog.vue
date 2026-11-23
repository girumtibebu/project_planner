<template>
  <!-- Keep this project's board (categories, checklist, pages, list lines, views, sidebar order) as a new template, or as an existing one's new content -->
  <Dialog :model-value="modelValue" title="Save as template" @update:model-value="(v) => emit('update:modelValue', v)">
    <div class="flex flex-col gap-3">
      <TabButtons
        v-if="templates.length"
        v-model="mode"
        :buttons="[
          { label: 'Save as new', value: 'new' },
          { label: 'Update template', value: 'replace' },
        ]"
      />
      <FormControl v-if="mode === 'new'" v-model="title" label="Title" placeholder="e.g. Corporate launch, full production" />
      <FormControl v-else v-model="replace" type="select" label="Template to replace" :options="templates.map((t) => ({ label: t.template_name, value: t.name }))" />
      <FormControl v-model="description" type="textarea" label="Description" placeholder="When to use it. Shown on the template card." />
      <p class="text-xs text-ink-gray-5">
        Keeps categories, work items as a checklist (no dates or people), pages, list lines (warehouse columns empty), views and the sidebar order.
        <template v-if="mode === 'replace'"><br /><b class="text-ink-gray-7">The template's old content is replaced.</b> Projects already made from it don't change.</template>
      </p>
    </div>
    <template #actions>
      <div class="flex justify-end gap-2">
        <Button label="Cancel" @click="emit('update:modelValue', false)" />
        <Button
          variant="solid"
          :label="mode === 'replace' ? 'Update template' : 'Save as new template'"
          :loading="saving"
          :disabled="mode === 'replace' ? !replace : !title.trim()"
          @click="save"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Button, Dialog, FormControl, TabButtons, toast } from 'frappe-ui'
import { api } from '../api'
import { ctx, fail } from '../store'

const props = defineProps({ modelValue: Boolean })
const emit = defineEmits(['update:modelValue'])
const mode = ref('new')
const title = ref('')
const description = ref('')
const replace = ref('')
const templates = ref([])
const saving = ref(false)

watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return
    title.value = description.value = ''
    // a project made from a template updates that template by default
    replace.value = ctx.project?.template || ''
    mode.value = replace.value ? 'replace' : 'new'
    try {
      templates.value = (await api.newProjectOptions()).templates
    } catch (err) {
      fail(err)
    }
  },
)
// picking the template to replace shows its description, to keep or change
watch(replace, (name) => (description.value = templates.value.find((t) => t.name === name)?.description || ''))

async function save() {
  saving.value = true
  try {
    const replacing = mode.value === 'replace'
    await api.saveAsTemplate(ctx.project.name, replacing ? null : title.value.trim(), description.value.trim(), replacing ? replace.value : null)
    emit('update:modelValue', false)
    toast.success(replacing ? 'Template replaced' : 'Template saved')
  } catch (err) {
    fail(err)
  } finally {
    saving.value = false
  }
}
</script>
