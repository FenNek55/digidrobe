<template>
  <v-container class="dd-page-container py-6 px-4 px-sm-6 pb-16" fluid>
    <!-- Header -->
    <div class="d-flex flex-wrap align-center justify-space-between ga-3 mb-5">
      <div>
        <h1 class="text-h4 font-weight-bold text-high-emphasis">My Wardrobe</h1>
        <p class="text-body-2 text-medium-emphasis mt-1 mb-0">
          <template v-if="wardrobeStore.loading && !wardrobeStore.loadedOnce">
            Loading your collection...
          </template>
          <template v-else>
            {{ wardrobeStore.total }} {{ wardrobeStore.total === 1 ? 'item' : 'items' }}
            {{ wardrobeStore.hasActiveFilters ? 'matching current filters' : 'in your closet' }}
          </template>
        </p>
      </div>

      <v-btn
        color="primary"
        size="large"
        variant="flat"
        rounded="pill"
        class="px-6"
        elevation="2"
        prepend-icon="mdi-plus"
        @click="openCreateDialog"
      >
        Add Item
      </v-btn>
    </div>

    <!-- Filters -->
    <WardrobeFilters
      :filters="wardrobeStore.filters"
      :available-filters="wardrobeStore.availableFilters"
      :has-active-filters="wardrobeStore.hasActiveFilters"
      @change="loadItems"
      @reset="handleResetFilters"
    />

    <!-- Loading Skeleton Grid -->
    <v-row v-if="wardrobeStore.loading && !wardrobeStore.items.length">
      <v-col
        v-for="n in 8"
        :key="n"
        cols="12"
        sm="6"
        md="4"
        lg="3"
        xl="2"
      >
        <v-card color="surface" class="dd-card dd-border-subtle overflow-hidden">
          <v-skeleton-loader type="image, article" />
        </v-card>
      </v-col>
    </v-row>

    <!-- Wardrobe Grid -->
    <TransitionGroup
      v-else-if="wardrobeStore.items.length"
      name="dd-grid"
      tag="div"
      class="v-row"
    >
      <v-col
        v-for="item in wardrobeStore.items"
        :key="item.id"
        cols="12"
        sm="6"
        md="4"
        lg="3"
        xl="2"
      >
        <WardrobeCard
          :item="item"
          :toggling="Boolean(togglingIds[item.id])"
          :is-new="newlyAddedId === item.id"
          @view="openViewDialog"
          @edit="openEditDialog"
          @delete="promptDelete"
          @toggle-favorite="handleToggleFavorite"
        />
      </v-col>
    </TransitionGroup>

    <!-- Empty State: No Matching Filters -->
    <v-card
      v-else-if="wardrobeStore.hasActiveFilters"
      color="surface"
      class="dd-card dd-border-subtle text-center py-12 px-6"
    >
      <div class="dd-empty-icon mb-4">
        <v-icon icon="mdi-filter-off-outline" color="primary" size="36" />
      </div>
      <h2 class="text-h6 font-weight-semibold mb-1">No matching items found</h2>
      <p class="text-body-2 text-medium-emphasis mb-5 mx-auto" style="max-width: 380px;">
        Try adjusting your search or clearing some filters to see more of your wardrobe.
      </p>
      <v-btn
        color="primary"
        variant="outlined"
        prepend-icon="mdi-filter-off-outline"
        @click="handleResetFilters"
      >
        Clear All Filters
      </v-btn>
    </v-card>

    <!-- Empty State: Empty Wardrobe -->
    <v-card
      v-else
      color="surface"
      class="dd-card dd-glass dd-border-subtle dd-fade-up text-center py-14 px-6"
    >
      <div class="dd-empty-icon mb-4">
        <v-icon icon="mdi-hanger" color="primary" size="38" />
      </div>
      <h2 class="text-h5 font-weight-semibold mb-2">Your closet is ready</h2>
      <p class="text-body-2 text-medium-emphasis mb-6 mx-auto" style="max-width: 420px;">
        Snap photos of your shirts, pants, jackets, and shoes from your phone or computer to organize your wardrobe and unlock AI outfit styling.
      </p>
      <v-btn
        color="primary"
        size="large"
        variant="flat"
        rounded="pill"
        class="px-6"
        prepend-icon="mdi-camera-plus-outline"
        @click="openCreateDialog"
      >
        Add Your First Item
      </v-btn>
    </v-card>

    <!-- Create / Edit Item Dialog -->
    <WardrobeItemDialog
      v-model="itemDialogOpen"
      :item="editingItem"
      @saved="handleItemSaved"
    />

    <!-- Detail View Dialog -->
    <v-dialog
      v-model="detailDialogOpen"
      max-width="760"
      scrollable
    >
      <v-card v-if="viewingItem" color="surface" class="dd-card overflow-hidden">
        <v-row no-gutters>
          <v-col cols="12" md="6" class="bg-surface-variant">
            <v-img
              :src="viewingItem.image_url"
              :alt="viewingItem.name"
              aspect-ratio="0.85"
              cover
              class="h-100"
            />
          </v-col>
          <v-col cols="12" md="6" class="d-flex flex-column">
            <div class="d-flex align-start justify-space-between pa-5 pb-2">
              <div>
                <v-chip size="small" color="primary" variant="tonal" class="mb-2">
                  {{ formatLabel(viewingItem.category) }}
                </v-chip>
                <h3 class="text-h5 font-weight-bold">{{ viewingItem.name }}</h3>
              </div>
              <v-btn
                icon="mdi-close"
                variant="text"
                size="small"
                aria-label="Close details"
                @click="detailDialogOpen = false"
              />
            </div>

            <v-card-text class="px-5 py-3 flex-grow-1">
              <div class="d-flex flex-wrap ga-2 mb-4">
                <v-chip size="small" variant="outlined">
                  <template #prepend>
                    <span
                      class="dd-color-dot mr-2"
                      :style="getColorSwatchStyle(viewingItem.color)"
                    />
                  </template>
                  {{ formatLabel(viewingItem.color) }}
                </v-chip>
                <v-chip size="small" variant="tonal" color="primary">
                  {{ formatLabel(viewingItem.season) }}
                </v-chip>
              </div>

              <v-list density="compact" class="bg-transparent px-0">
                <v-list-item v-if="viewingItem.brand" class="px-0">
                  <v-list-item-subtitle class="text-caption">Brand</v-list-item-subtitle>
                  <v-list-item-title class="text-body-2 font-weight-medium">
                    {{ viewingItem.brand }}
                  </v-list-item-title>
                </v-list-item>
                <v-list-item v-if="viewingItem.size" class="px-0">
                  <v-list-item-subtitle class="text-caption">Size</v-list-item-subtitle>
                  <v-list-item-title class="text-body-2 font-weight-medium">
                    {{ viewingItem.size }}
                  </v-list-item-title>
                </v-list-item>
                <v-list-item v-if="viewingItem.description" class="px-0">
                  <v-list-item-subtitle class="text-caption">Notes</v-list-item-subtitle>
                  <div class="text-body-2 dd-pre-wrap mt-1">
                    {{ viewingItem.description }}
                  </div>
                </v-list-item>
              </v-list>
            </v-card-text>

            <v-divider />

            <v-card-actions class="pa-4 justify-space-between">
              <v-btn
                variant="text"
                :color="viewingItem.is_favorite ? 'error' : undefined"
                :prepend-icon="viewingItem.is_favorite ? 'mdi-heart' : 'mdi-heart-outline'"
                @click="handleToggleFavorite(viewingItem)"
              >
                {{ viewingItem.is_favorite ? 'Favorited' : 'Favorite' }}
              </v-btn>
              <div class="d-flex ga-2">
                <v-btn
                  variant="text"
                  color="error"
                  icon="mdi-trash-can-outline"
                  aria-label="Delete item"
                  @click="promptDeleteFromDetail"
                />
                <v-btn
                  color="primary"
                  variant="flat"
                  prepend-icon="mdi-pencil-outline"
                  @click="editFromDetail"
                >
                  Edit
                </v-btn>
              </div>
            </v-card-actions>
          </v-col>
        </v-row>
      </v-card>
    </v-dialog>

    <!-- Delete Confirmation Dialog -->
    <ConfirmDialog
      v-model="deleteDialogOpen"
      title="Delete clothing item?"
      :message="deleteMessage"
      confirm-text="Delete"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </v-container>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useWardrobeStore } from '@/stores/wardrobe'
import { useUiStore } from '@/stores/ui'
import { extractErrorMessage } from '@/api/client'
import { formatLabel, getColorSwatchStyle } from '@/constants/wardrobe'
import WardrobeFilters from '@/components/WardrobeFilters.vue'
import WardrobeCard from '@/components/WardrobeCard.vue'
import WardrobeItemDialog from '@/components/WardrobeItemDialog.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'

const wardrobeStore = useWardrobeStore()
const uiStore = useUiStore()

const itemDialogOpen = ref(false)
const editingItem = ref(null)
const detailDialogOpen = ref(false)
const viewingItem = ref(null)
const deleteDialogOpen = ref(false)
const deletingItem = ref(null)
const deleting = ref(false)
const togglingIds = reactive({})
const newlyAddedId = ref(null)
let newlyAddedTimer = null

const deleteMessage = computed(() => {
  if (!deletingItem.value) return 'Are you sure you want to delete this item?'
  return `Remove "${deletingItem.value.name}" from your wardrobe? This action cannot be undone.`
})

async function loadItems() {
  try {
    await wardrobeStore.fetchItems()
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Failed to load wardrobe items.'))
  }
}

function handleResetFilters() {
  wardrobeStore.resetFilters()
  loadItems()
}

function openCreateDialog() {
  editingItem.value = null
  itemDialogOpen.value = true
}

function openEditDialog(item) {
  editingItem.value = item
  itemDialogOpen.value = true
}

function handleItemSaved(saved) {
  if (!editingItem.value && saved?.id) {
    newlyAddedId.value = saved.id
    if (newlyAddedTimer) clearTimeout(newlyAddedTimer)
    newlyAddedTimer = setTimeout(() => {
      newlyAddedId.value = null
    }, 2400)
  }
}

function openViewDialog(item) {
  viewingItem.value = item
  detailDialogOpen.value = true
}

function editFromDetail() {
  const item = viewingItem.value
  detailDialogOpen.value = false
  if (item) {
    openEditDialog(item)
  }
}

function promptDelete(item) {
  deletingItem.value = item
  deleteDialogOpen.value = true
}

function promptDeleteFromDetail() {
  const item = viewingItem.value
  detailDialogOpen.value = false
  if (item) {
    promptDelete(item)
  }
}

async function handleToggleFavorite(item) {
  togglingIds[item.id] = true
  try {
    const updated = await wardrobeStore.toggleFavorite(item.id)
    if (viewingItem.value?.id === item.id) {
      viewingItem.value = updated
    }
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Could not update favorite status.'))
  } finally {
    delete togglingIds[item.id]
  }
}

async function confirmDelete() {
  if (!deletingItem.value) return
  deleting.value = true
  try {
    await wardrobeStore.deleteItem(deletingItem.value.id)
    uiStore.showSuccess('Item removed from your wardrobe.')
    deleteDialogOpen.value = false
    deletingItem.value = null
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Failed to delete item.'))
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  loadItems()
})

onBeforeUnmount(() => {
  if (newlyAddedTimer) clearTimeout(newlyAddedTimer)
})
</script>
