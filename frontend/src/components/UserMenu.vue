<template>
  <!-- the signed-in user: how the app looks (light, dark or the system's), and log out -->
  <Popover align="start">
    <template #trigger>
      <button
        type="button"
        class="flex w-full items-center gap-2 rounded-md px-1.5 py-1 text-sm text-ink-gray-8 hover:bg-surface-gray-2"
        :class="collapsed && 'justify-center'"
        :title="name"
      >
        <Avatar :label="name" :image="image" size="sm" />
        <span v-if="!collapsed" class="truncate">{{ name }}</span>
      </button>
    </template>
    <template #default>
      <div class="w-72 p-3">
        <div class="mb-3 text-sm font-medium text-ink-gray-8">{{ name }}</div>
        <ThemeSwitcher label="Appearance" description="Light, dark, or follow the system" />
        <div class="mt-3 border-t border-outline-gray-1 pt-2">
          <Button variant="ghost" icon-left="lucide-log-out" label="Log out" class="w-full justify-start" @click="logout" />
        </div>
      </div>
    </template>
  </Popover>
</template>

<script setup>
import { computed } from 'vue'
import { Avatar, Button, Popover, ThemeSwitcher } from 'frappe-ui'
import { ctx, memberIndex, memberName } from '../store'

defineProps({ collapsed: Boolean })

const name = computed(() => memberName(ctx.user) || ctx.user)
const image = computed(() => memberIndex.value[ctx.user]?.user_image)

function logout() {
  window.location.href = '/?cmd=web_logout'
}
</script>
