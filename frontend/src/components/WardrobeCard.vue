<template>
  <v-card
    color="surface"
    class="dd-card dd-card-hover dd-border-subtle d-flex flex-column h-100 overflow-hidden cursor-pointer"
    :class="{ 'dd-card-newly-added': isNew }"
    tabindex="0"
    role="button"
    :aria-label="`View details for ${item.name}`"
    @click="$emit('view', item)"
    @keydown.enter.self="$emit('view', item)"
    @keydown.space.self.prevent="$emit('view', item)"
  >
    <div class="position-relative dd-card-media">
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

      <div class="position-absolute top-0 left-0 right-0 pa-3 d-flex align-center justify-space-between dd-image-gradient">
        <v-chip
          size="small"
          variant="flat"
          class="dd-glass-pill font-weight-semibold"
        >
          {{ formatLabel(item.category) }}
        </v-chip>

        <v-btn
          icon
          size="small"
          variant="flat"
          class="dd-glass-pill"
          :loading="toggling"
          :aria-label="item.is_favorite ? 'Remove from favorites' : 'Add to favorites'"
          @click.stop="onFavoriteClick"
        >
          <v-icon
            :key="String(item.is_favorite)"
            :icon="item.is_favorite ? 'mdi-heart' : 'mdi-heart-outline'"
            :color="item.is_favorite ? 'error' : undefined"
            :class="{ 'dd-heart-pop': item.is_favorite }"
            size="19"
          />
        </v-btn>
      </div>
    </div>

    <v-card-text class="pa-4 pb-2 flex-grow-1 d-flex flex-column">
      <div class="text-subtitle-2 font-weight-semibold text-truncate mb-1">
        {{ item.name }}
      </div>

      <div class="d-flex align-center flex-wrap ga-1 mb-3 text-caption text-medium-emphasis">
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
        <v-chip size="x-small" variant="tonal" color="primary" class="font-weight-medium">
          {{ formatLabel(item.season) }}
        </v-chip>
      </div>
    </v-card-text>

    <v-divider class="mx-4 opacity-50" />

    <v-card-actions class="px-3 py-2 justify-end ga-1" @click.stop>
      <v-btn
        size="small"
        variant="text"
        rounded="pill"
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

const props = defineProps({
  item: {
    type: Object,
    required: true,
  },
  toggling: {
    type: Boolean,
    default: false,
  },
  isNew: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['view', 'edit', 'delete', 'toggle-favorite'])

function onFavoriteClick() {
  emit('toggle-favorite', props.item)
}
</script>
