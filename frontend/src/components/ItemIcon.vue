<template>
  <!-- one icon for a sidebar item, a page or a group: a Lucide icon in its colour, or an emoji saved before -->
  <span v-if="isLucide(icon)" :class="[splitIcon(icon).name, splitIcon(icon).color || fallbackColor]" class="inline-block shrink-0" />
  <span v-else-if="icon" class="inline-flex shrink-0 items-center leading-none">{{ icon }}</span>
</template>

<script setup>
import { isLucide, splitIcon } from '../icons'

defineProps({
  icon: { type: String, default: '' },
  fallbackColor: { type: String, default: '' }, // the row's own colour, when the icon has none
})
</script>
