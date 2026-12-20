<template>
  <v-card
    color="surface"
    class="dd-card dd-card-hover dd-border-subtle d-flex flex-column h-100 overflow-hidden cursor-pointer"
    @click="$emit('view', item)"
  >
    <div class="position-relative">
      <v-img
        :src="item.image_url"
        :alt="item.name"
        aspect-ratio="0.85"
        cover
        class="bg-surface-variant"
      >
        <template #placeholder>
          <div class="d-flex align-center justify-center fill-height">
            <v-progress-circular indeterminate color="primary" size="28" width="2" />
          </div>
        </template>
        <template #error>
          <div class="d-flex flex-column align-center justify-center fill-height text-medium-emphasis">
            <v-icon icon="mdi-image-off-outline" size="34" />
            <span class="text-caption mt-1">Image unavailable</span>
          </div>
        </template>
      </v-img>

      <div class="position-absolute top-0 left-0 right-0 pa-2 d-flex align-center justify-space-between dd-image-gradient">
        <v-chip
          size="small"
          color="surface"
          variant="flat"
          class="font-weight-medium text-high-emphasis"
        >
          {{ formatLabel(item.category) }}
        </v-chip>

        <v-btn
          icon
          size="small"
          variant="flat"
          color="surface"
          :loading="toggling"
          :aria-label="item.is_favorite ? 'Remove from favorites' : 'Add to favorites'"
          @click.stop="$emit('toggle-favorite', item)"
        >
          <v-icon
            :icon="item.is_favorite ? 'mdi-heart' : 'mdi-heart-outline'"
            :color="item.is_favorite ? 'error' : undefined"
            size="19"
          />
        </v-btn>
      </div>
    </div>

    <v-card-text class="pa-3 pb-2 flex-grow-1 d-flex flex-column">
      <div class="text-subtitle-2 font-weight-semibold text-truncate mb-1">
        {{ item.name }}
      </div>

      <div class="d-flex align-center flex-wrap ga-1 mb-2 text-caption text-medium-emphasis">
        <span class="d-inline-flex align-center ga-1 mr-1">
          <span
            class="dd-color-dot"
            :style="getColorSwatchStyle(item.color)"
          />
          <span>{{ formatLabel(item.color) }}</span>
        </span>
        <span v-if="item.brand" class="text-truncate">· {{ item.brand }}</span>
        <span v-if="item.size">· {{ item.size }}</span>
      </div>

      <div class="d-flex flex-wrap ga-1 mt-auto">
        <v-chip size="x-small" variant="tonal" color="primary">
          {{ formatLabel(item.season) }}
        </v-chip>
        <v-chip size="x-small" variant="tonal" color="secondary">
          {{ formatLabel(item.occasion) }}
        </v-chip>
      </div>
    </v-card-text>

    <v-divider />

    <v-card-actions class="px-2 py-1 justify-end ga-1" @click.stop>
      <v-btn
        size="small"
        variant="text"
        prepend-icon="mdi-pencil-outline"
        @click="$emit('edit', item)"
      >
        Edit
      </v-btn>
      <v-btn
        size="small"
        variant="text"
        color="error"
        icon="mdi-trash-can-outline"
        aria-label="Delete item"
        @click="$emit('delete', item)"
      />
    </v-card-actions>
  </v-card>
</template>

<script setup>
import { formatLabel, getColorSwatchStyle } from '@/constants/wardrobe'

defineProps({
  item: {
    type: Object,
    required: true,
  },
  toggling: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['view', 'edit', 'delete', 'toggle-favorite'])
</script>
