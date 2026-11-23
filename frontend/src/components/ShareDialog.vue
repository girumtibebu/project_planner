<template>
  <!-- Share pages: privately with the project, publicly by a link that expires, or as a PDF -->
  <Dialog :model-value="modelValue" :options="{ title: 'Share' }" @update:model-value="(v) => emit('update:modelValue', v)">
    <template #body-content>
      <div class="flex flex-col gap-5">
        <section class="flex flex-col gap-2">
          <div class="text-sm font-medium text-ink-gray-8">Private</div>
          <p class="text-sm text-ink-gray-5">Opens for people who have access to this project.</p>
          <div class="flex gap-2">
            <TextInput :model-value="teamUrl" readonly size="sm" class="flex-1" />
            <Button label="Copy" @click="copy(teamUrl)" />
          </div>
        </section>

        <section class="flex flex-col gap-3 border-t border-outline-gray-1 pt-4">
          <div class="text-sm font-medium text-ink-gray-8">Pages to share</div>
          <Checkbox v-model="allPages" label="All pages" />
          <div v-if="!allPages" class="grid max-h-40 grid-cols-2 gap-x-4 gap-y-1 overflow-y-auto">
            <Checkbox
              v-for="p in ctx.pages"
              :key="p.name"
              :model-value="picked.includes(p.name)"
              :label="p.title"
              @update:model-value="(v) => togglePage(p.name, v)"
            />
          </div>
        </section>

        <section class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
          <div class="text-sm font-medium text-ink-gray-8">Public</div>
          <p class="text-sm text-ink-gray-5">Anyone with the link can read these pages, without signing in, until it expires.</p>
          <div class="flex items-end gap-2">
            <TextInput v-model="days" type="number" size="sm" placeholder="Days" class="w-28" />
            <span class="pb-1.5 text-sm text-ink-gray-5">days</span>
            <Button variant="solid" label="Create link" :loading="busy" @click="createPublic" />
          </div>
          <div v-for="link in links" :key="link.name" class="flex items-center gap-2 text-sm">
            <span class="min-w-0 flex-1 truncate text-ink-gray-7">{{ link.url }}</span>
            <span class="shrink-0 text-ink-gray-5">{{ link.revoked ? 'Revoked' : link.expires_on ? `until ${link.expires_on}` : '' }}</span>
            <Button v-if="!link.revoked" size="sm" variant="ghost" label="Copy" @click="copy(absolute(link.url))" />
            <Button v-if="!link.revoked" size="sm" variant="ghost" label="Revoke" @click="revoke(link)" />
          </div>
        </section>

        <section class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
          <div class="text-sm font-medium text-ink-gray-8">Export</div>
          <p class="text-sm text-ink-gray-5">A PDF of the pages chosen above. It has no expiry.</p>
          <div>
            <Button icon-left="lucide-file-down" label="Export PDF" @click="exportPdf" />
          </div>
        </section>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Checkbox, Dialog, TextInput, toast } from 'frappe-ui'
import { api } from '../api'
import { ctx, fail } from '../store'

const props = defineProps({ modelValue: Boolean })
const emit = defineEmits(['update:modelValue'])

const allPages = ref(true)
const picked = reactive([])
const days = ref('30')
const links = ref([])
const busy = ref(false)

const teamUrl = computed(() => window.location.href.split('?')[0])
const absolute = (url) => `${window.location.origin}${url}`

function togglePage(name, on) {
  const i = picked.indexOf(name)
  if (on && i < 0) picked.push(name)
  if (!on && i >= 0) picked.splice(i, 1)
}

function chosenPages() {
  return allPages.value ? [] : [...picked]
}

async function loadLinks() {
  try {
    links.value = await api.listShares(ctx.project.name)
  } catch (err) {
    fail(err)
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    allPages.value = true
    picked.splice(0)
    loadLinks()
  },
)

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    toast.success('Copied')
  } catch (err) {
    fail(err)
  }
}

async function createPublic() {
  const n = Number(days.value)
  if (!n || n < 1) return toast.error('Set how many days the link lasts')
  if (!allPages.value && !picked.length) return toast.error('Choose the pages to share')
  busy.value = true
  try {
    const made = await api.createShare(ctx.project.name, 'Public link', JSON.stringify(chosenPages()), allPages.value, n)
    await copy(absolute(made.url))
    await loadLinks()
  } catch (err) {
    fail(err)
  } finally {
    busy.value = false
  }
}

async function revoke(link) {
  try {
    await api.revokeShare(link.name)
    await loadLinks()
  } catch (err) {
    fail(err)
  }
}

function exportPdf() {
  if (!allPages.value && !picked.length) return toast.error('Choose the pages to export')
  const params = new URLSearchParams({
    project: ctx.project.name,
    pages: JSON.stringify(chosenPages()),
    all_pages: allPages.value ? 1 : 0,
  })
  Object.assign(document.createElement('a'), { href: `/api/method/project_planner.planner.share.export_pdf?${params}` }).click()
}
</script>
