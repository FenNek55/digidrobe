<template>
  <v-card color="surface" class="dd-card dd-border-subtle pa-3 pa-sm-4 mb-5">
    <div class="d-flex flex-wrap align-center ga-3">
      <v-text-field
        v-model="searchInput"
        prepend-inner-icon="mdi-magnify"
        placeholder="Search clothes, brand, color..."
        hide-details
        clearable
        class="flex-grow-1"
        style="min-width: 210px;"
        aria-label="Search wardrobe"
        @click:clear="onClearSearch"
      />

      <v-chip
        :color="filters.favorite ? 'error' : undefined"
        :variant="filters.favorite ? 'flat' : 'outlined'"
        :prepend-icon="filters.favorite ? 'mdi-heart' : 'mdi-heart-outline'"
        size="large"
        class="font-weight-medium"
        @click="toggleFavoriteFilter"
      >
        Favorites
      </v-chip>

      <v-select
        v-model="filters.sort"
        :items="SORT_OPTIONS"
        item-title="title"
        item-value="value"
        label="Sort"
        hide-details
        style="min-width: 155px; max-width: 190px;"
        class="d-none d-sm-flex"
        @update:model-value="emitChange"
      />

      <v-btn
        class="d-md-none"
        variant="tonal"
        :color="activeFilterCount > 0 ? 'primary' : undefined"
        prepend-icon="mdi-tune-variant"
        @click="mobileExpanded = !mobileExpanded"
      >
        Filters
        <v-badge
          v-if="activeFilterCount > 0"
          :content="activeFilterCount"
          color="primary"
          inline
          class="ml-1"
        />
      </v-btn>
    </div>

    <v-expand-transition>
      <div v-show="showFilterRow" class="pt-3 mt-3 border-t">
        <v-row dense align="center">
          <v-col cols="6" sm="3" md="2" class="flex-grow-1">
            <v-select
              v-model="filters.category"
              :items="categoryItems"
              label="Category"
              clearable
              hide-details
              @update:model-value="emitChange"
            />
          </v-col>

          <v-col cols="6" sm="3" md="2" class="flex-grow-1">
            <v-select
              v-model="filters.color"
              :items="colorItems"
              label="Color"
              clearable
              hide-details
              @update:model-value="emitChange"
            >
              <template #item="{ props: itemProps, item }">
                <v-list-item v-bind="itemProps">
                  <template #prepend>
                    <span
                      class="dd-color-dot mr-3"
                      :style="getColorSwatchStyle(item.raw.value)"
                    />
                  </template>
                </v-list-item>
              </template>
              <template #selection="{ item }">
                <div class="d-flex align-center ga-2 text-truncate">
                  <span
                    class="dd-color-dot"
                    :style="getColorSwatchStyle(item.raw.value)"
                  />
                  <span>{{ item.raw.title }}</span>
                </div>
              </template>
            </v-select>
          </v-col>

          <v-col cols="6" sm="3" md="2" class="flex-grow-1">
            <v-select
              v-model="filters.season"
              :items="seasonItems"
              label="Season"
              clearable
              hide-details
              @update:model-value="emitChange"
            />
          </v-col>

          <v-col cols="6" sm="3" md="2" class="flex-grow-1">
            <v-select
              v-model="filters.occasion"
              :items="occasionItems"
              label="Occasion"
              clearable
              hide-details
              @update:model-value="emitChange"
            />
          </v-col>

          <v-col cols="12" class="d-sm-none">
            <v-select
              v-model="filters.sort"
              :items="SORT_OPTIONS"
              item-title="title"
              item-value="value"
              label="Sort"
              hide-details
              @update:model-value="emitChange"
            />
          </v-col>

          <v-col v-if="hasActiveFilters" cols="12" md="auto" class="d-flex justify-end">
            <v-btn
              variant="text"
              color="primary"
              prepend-icon="mdi-filter-off-outline"
              size="small"
              @click="clearAll"
            >
              Clear filters
            </v-btn>
          </v-col>
        </v-row>
      </div>
    </v-expand-transition>
  </v-card>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useDisplay } from 'vuetify'
import {
  CATEGORIES,
  COLORS,
  OCCASIONS,
  SEASONS,
  SORT_OPTIONS,
  getColorSwatchStyle,
  toSelectItems,
} from '@/constants/wardrobe'

const props = defineProps({
  filters: {
    type: Object,
    required: true,
  },
  availableFilters: {
    type: Object,
    default: () => ({}),
  },
  hasActiveFilters: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['change', 'reset'])

const { mdAndUp } = useDisplay()
const mobileExpanded = ref(false)
const searchInput = ref(props.filters.search || '')
let debounceTimer = null

const showFilterRow = computed(() => mdAndUp.value || mobileExpanded.value)

const categoryItems = computed(() => {
  const source = props.availableFilters?.categories?.length
    ? props.availableFilters.categories
    : CATEGORIES
  return toSelectItems(source)
})

const colorItems = computed(() => {
  const source = props.availableFilters?.colors?.length
    ? props.availableFilters.colors
    : COLORS
  return toSelectItems(source)
})

const seasonItems = computed(() => {
  const source = props.availableFilters?.seasons?.length
    ? props.availableFilters.seasons
    : SEASONS
  return toSelectItems(source)
})

const occasionItems = computed(() => {
  const source = props.availableFilters?.occasions?.length
    ? props.availableFilters.occasions
    : OCCASIONS
  return toSelectItems(source)
})

const activeFilterCount = computed(() => {
  let count = 0
  if (props.filters.category) count += 1
  if (props.filters.color) count += 1
  if (props.filters.season) count += 1
  if (props.filters.occasion) count += 1
  return count
})

watch(
  () => props.filters.search,
  (val) => {
    if (val !== searchInput.value) {
      searchInput.value = val || ''
    }
  },
)

watch(searchInput, (val) => {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
  debounceTimer = setTimeout(() => {
    const normalized = val || ''
    if (props.filters.search !== normalized) {
      props.filters.search = normalized
      emit('change')
    }
  }, 300)
})

function onClearSearch() {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
  searchInput.value = ''
  props.filters.search = ''
  emit('change')
}

function toggleFavoriteFilter() {
  props.filters.favorite = !props.filters.favorite
  emit('change')
}

function emitChange() {
  emit('change')
}

function clearAll() {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
  searchInput.value = ''
  emit('reset')
}

onBeforeUnmount(() => {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
})
</script>
