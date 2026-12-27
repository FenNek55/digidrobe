<template>
  <div class="dd-ai-fab-wrapper">
    <v-tooltip text="Ask AI Stylist" location="left">
      <template #activator="{ props: tooltipProps }">
        <div class="position-relative d-inline-flex">
          <span class="dd-fab-ring" aria-hidden="true" />
          <v-btn
            v-bind="tooltipProps"
            size="64"
            icon
            variant="flat"
            class="dd-fab-btn"
            aria-label="Ask AI Stylist"
            @click="aiStore.openDialog()"
          >
            <v-icon icon="mdi-auto-fix" size="28" color="white" class="dd-fab-icon" />
          </v-btn>
        </div>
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
  bottom: calc(24px + env(safe-area-inset-bottom, 0px));
  right: calc(24px + env(safe-area-inset-right, 0px));
  z-index: 1000;
}
</style>
