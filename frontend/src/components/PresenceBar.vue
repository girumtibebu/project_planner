<template>
  <!-- who else is on this view, and who is editing it right now -->
  <div v-if="others.length" class="flex items-center gap-2 text-xs text-ink-gray-5">
    <span v-if="editing.length" class="inline-flex items-center gap-1 text-ink-green-4">
      <span class="size-1.5 rounded-full bg-current" />{{ editingNames }} editing
    </span>
    <span v-else>Also here</span>
    <Avatars :users="others.map((u) => u.user)" :max="4" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { ctx, memberName } from '../store'
import { joinScope, leaveScope, presence } from '../live'
import Avatars from './Avatars.vue'

const props = defineProps({ scope: { type: String, required: true } })

const others = computed(() => presence.users.filter((u) => u.scopes.includes(props.scope) && u.user !== ctx.user))
const editing = computed(() => others.value.filter((u) => u.editing))
const editingNames = computed(() => editing.value.map((u) => memberName(u.user)).join(', '))

onMounted(() => joinScope(props.scope))
watch(
  () => props.scope,
  (next, prev) => {
    leaveScope(prev)
    joinScope(next)
  },
)
onBeforeUnmount(() => leaveScope(props.scope))
</script>
