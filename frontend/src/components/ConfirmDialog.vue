<template>
  <v-dialog
    :model-value="modelValue"
    max-width="440"
    :persistent="loading"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <v-card class="pa-2">
      <v-card-title class="d-flex align-center ga-3 pt-4 px-4 text-h6">
        <v-avatar :color="color" variant="tonal" size="40">
          <v-icon :icon="icon" size="22" />
        </v-avatar>
        <span>{{ title }}</span>
      </v-card-title>

      <v-card-text class="px-4 pt-3 text-body-2 text-medium-emphasis">
        {{ message }}
      </v-card-text>

      <v-card-actions class="px-4 pb-4 pt-2 justify-end ga-2">
        <v-btn
          variant="text"
          :disabled="loading"
          @click="$emit('update:modelValue', false)"
        >
          {{ cancelText }}
        </v-btn>
        <v-btn
          :color="color"
          variant="flat"
          :loading="loading"
          @click="$emit('confirm')"
        >
          {{ confirmText }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    default: 'Confirm action',
  },
  message: {
    type: String,
    default: 'Are you sure you want to continue? This cannot be undone.',
  },
  confirmText: {
    type: String,
    default: 'Delete',
  },
  cancelText: {
    type: String,
    default: 'Cancel',
  },
  color: {
    type: String,
    default: 'error',
  },
  icon: {
    type: String,
    default: 'mdi-trash-can-outline',
  },
  loading: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['update:modelValue', 'confirm'])
</script>
