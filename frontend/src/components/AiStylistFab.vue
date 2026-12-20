<template>
  <div class="dd-ai-fab-wrapper">
    <v-tooltip text="Ask AI Stylist" location="left">
      <template #activator="{ props: tooltipProps }">
        <v-btn
          v-bind="tooltipProps"
          color="primary"
          size="x-large"
          icon
          class="dd-fab-btn"
          aria-label="Ask AI Stylist"
          @click="aiStore.openDialog()"
        >
          <v-icon icon="mdi-auto-fix" size="28" />
        </v-btn>
      </template>
    </v-tooltip>
  </div>
</template>

<script setup>
import { useAiStore } from '@/stores/ai'

const aiStore = useAiStore()
</script>

<style scoped>
.dd-ai-fab-wrapper {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 1000;
}
</style>
