<template>
  <v-container class="dd-page-container py-6 px-4 px-sm-6 pb-16" fluid>
    <div class="d-flex flex-wrap align-center justify-space-between ga-3 mb-6">
      <div>
        <h1 class="text-h4 font-weight-bold text-high-emphasis">AI Outfits</h1>
        <p class="text-body-2 text-medium-emphasis mt-1 mb-0">
          Your saved outfit suggestions and virtual try-on previews
        </p>
      </div>

      <v-btn
        size="large"
        variant="flat"
        rounded="pill"
        class="dd-gradient-btn px-6"
        prepend-icon="mdi-auto-fix"
        @click="aiStore.openDialog()"
      >
        Ask AI Stylist
      </v-btn>
    </div>

    <!-- Loading Skeleton -->
    <v-row v-if="aiStore.outfitsLoading && !aiStore.outfits.length">
      <v-col v-for="n in 4" :key="n" cols="12" lg="6">
        <v-card color="surface" class="dd-card dd-border-subtle">
          <v-skeleton-loader type="image, article" />
        </v-card>
      </v-col>
    </v-row>

    <!-- Outfits History Grid -->
    <TransitionGroup
      v-else-if="aiStore.outfits.length"
      name="dd-grid"
      tag="div"
      class="v-row"
    >
      <v-col
        v-for="outfit in aiStore.outfits"
        :key="outfit.id"
        cols="12"
        lg="6"
      >
        <v-card color="surface" class="dd-card dd-card-hover dd-border-subtle h-100 d-flex flex-column overflow-hidden">
          <v-row no-gutters class="flex-grow-1">
            <!-- Preview Image -->
            <v-col
              v-if="outfit.preview_image_url"
              cols="12"
              sm="5"
              class="bg-surface-variant"
            >
              <v-img
                :src="outfit.preview_image_url"
                :alt="outfit.title"
                aspect-ratio="0.78"
                cover
                class="h-100"
                style="cursor: pointer;"
                @click="aiStore.openDialog(outfit)"
              >
                <template #placeholder>
                  <div class="d-flex align-center justify-center fill-height">
                    <v-progress-circular indeterminate color="primary" size="28" />
                  </div>
                </template>
              </v-img>
            </v-col>

            <!-- Content -->
            <v-col cols="12" :sm="outfit.preview_image_url ? 7 : 12" class="d-flex flex-column">
              <div class="pa-4 pb-2 flex-grow-1">
                <div class="d-flex align-start justify-space-between ga-2 mb-1">
                  <h2 class="text-h6 font-weight-semibold leading-tight">
                    {{ outfit.title }}
                  </h2>
                  <v-btn
                    icon="mdi-trash-can-outline"
                    variant="text"
                    size="small"
                    color="error"
                    aria-label="Delete outfit"
                    @click="promptDelete(outfit)"
                  />
                </div>

                <div class="text-caption text-medium-emphasis mb-2">
                  {{ formatRelativeDate(outfit.created_at) }}
                </div>

                <v-chip
                  size="small"
                  variant="tonal"
                  color="primary"
                  prepend-icon="mdi-comment-quote-outline"
                  class="mb-3"
                  style="max-width: 100%;"
                >
                  <span class="text-truncate">{{ outfit.prompt }}</span>
                </v-chip>

                <p class="text-body-2 text-medium-emphasis dd-truncate-2 mb-3">
                  {{ outfit.styling_notes }}
                </p>

                <div v-if="outfit.items?.length">
                  <div class="text-caption font-weight-semibold text-medium-emphasis mb-2">
                    Pieces ({{ outfit.items.length }})
                  </div>
                  <div class="d-flex flex-wrap ga-2">
                    <v-tooltip
                      v-for="piece in outfit.items"
                      :key="piece.id"
                      :text="piece.name"
                      location="top"
                    >
                      <template #activator="{ props: tooltipProps }">
                        <v-avatar
                          v-bind="tooltipProps"
                          rounded="lg"
                          size="52"
                          class="dd-border-subtle bg-surface-variant"
                        >
                          <v-img :src="piece.image_url" :alt="piece.name" cover />
                        </v-avatar>
                      </template>
                    </v-tooltip>
                  </div>
                </div>

                <v-alert
                  v-if="outfit.preview_warning && !outfit.preview_image_url"
                  type="warning"
                  variant="tonal"
                  density="compact"
                  class="mt-3 text-caption"
                >
                  {{ outfit.preview_warning }}
                </v-alert>
              </div>

              <v-divider />

              <v-card-actions class="px-4 py-2 justify-end">
                <v-btn
                  variant="text"
                  color="primary"
                  size="small"
                  prepend-icon="mdi-open-in-new"
                  @click="aiStore.openDialog(outfit)"
                >
                  View Full Outfit
                </v-btn>
              </v-card-actions>
            </v-col>
          </v-row>
        </v-card>
      </v-col>
    </TransitionGroup>

    <!-- Empty State -->
    <v-card
      v-else
      color="surface"
      class="dd-card dd-glass dd-border-subtle dd-fade-up text-center py-14 px-6"
    >
      <div class="dd-empty-icon mb-4">
        <v-icon icon="mdi-creation-outline" color="primary" size="38" />
      </div>
      <h2 class="text-h5 font-weight-semibold mb-2">No saved outfits yet</h2>
      <p class="text-body-2 text-medium-emphasis mb-6 mx-auto" style="max-width: 420px;">
        Describe the occasion, mood, or weather and let the AI Stylist put together complete outfits from the clothes you already own.
      </p>
      <v-btn
        color="primary"
        size="large"
        variant="flat"
        prepend-icon="mdi-auto-fix"
        @click="aiStore.openDialog()"
      >
        Generate Your First Outfit
      </v-btn>
    </v-card>

    <ConfirmDialog
      v-model="deleteDialogOpen"
      title="Delete saved outfit?"
      :message="deleteMessage"
      confirm-text="Delete"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </v-container>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useAiStore } from '@/stores/ai'
import { useUiStore } from '@/stores/ui'
import { extractErrorMessage } from '@/api/client'
import { formatRelativeDate } from '@/constants/wardrobe'
import ConfirmDialog from '@/components/ConfirmDialog.vue'

const aiStore = useAiStore()
const uiStore = useUiStore()

const deleteDialogOpen = ref(false)
const deletingOutfit = ref(null)
const deleting = ref(false)

const deleteMessage = computed(() => {
  if (!deletingOutfit.value) return 'Remove this saved outfit from your history?'
  return `Remove "${deletingOutfit.value.title}" from your saved outfits?`
})

async function loadOutfits() {
  try {
    await aiStore.fetchOutfits()
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Failed to load saved outfits.'))
  }
}

function promptDelete(outfit) {
  deletingOutfit.value = outfit
  deleteDialogOpen.value = true
}

async function confirmDelete() {
  if (!deletingOutfit.value) return
  deleting.value = true
  try {
    await aiStore.deleteOutfit(deletingOutfit.value.id)
    uiStore.showSuccess('Outfit deleted.')
    deleteDialogOpen.value = false
    deletingOutfit.value = null
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Failed to delete outfit.'))
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  loadOutfits()
})
</script>
