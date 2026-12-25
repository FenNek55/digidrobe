<template>
  <v-dialog
    :model-value="aiStore.dialogOpen"
    :fullscreen="smAndDown"
    max-width="980"
    scrollable
    :persistent="aiStore.generating"
    @update:model-value="onDialogModelUpdate"
  >
    <v-card color="surface" class="dd-card">
      <v-card-title class="d-flex align-center justify-space-between px-5 py-4 border-b">
        <div class="d-flex align-center ga-3">
          <v-avatar size="40" rounded="xl" class="dd-gradient-bg elevation-2">
            <v-icon icon="mdi-auto-fix" size="21" color="white" />
          </v-avatar>
          <div>
            <div class="text-h6 font-weight-semibold leading-tight">AI Outfit Stylist</div>
            <div class="text-caption text-medium-emphasis">
              Curated from your Digidrobe wardrobe
            </div>
          </div>
        </div>
        <v-btn
          icon="mdi-close"
          variant="text"
          size="small"
          :disabled="aiStore.generating"
          aria-label="Close AI Stylist"
          @click="aiStore.closeDialog()"
        />
      </v-card-title>

      <v-card-text class="pa-5">
        <!-- Status Banners -->
        <v-alert
          v-if="statusLoaded && !aiConfigured"
          type="warning"
          variant="tonal"
          icon="mdi-key-outline"
          class="mb-4"
        >
          <div class="font-weight-semibold">AI Stylist is not configured yet</div>
          <div class="text-body-2">
            Add your Google AI Studio API key (<code>GEMINI_API_KEY</code>) to the server environment and restart the backend container to enable outfit generation.
          </div>
        </v-alert>

        <v-alert
          v-else-if="statusLoaded && wardrobeEmpty"
          type="info"
          variant="tonal"
          icon="mdi-wardrobe-outline"
          class="mb-4"
        >
          <div class="d-flex flex-wrap align-center justify-space-between ga-2">
            <div>
              <div class="font-weight-semibold">Your wardrobe is empty</div>
              <div class="text-body-2">
                Add a few clothing items first so the AI Stylist can build outfits from what you own.
              </div>
            </div>
            <v-btn
              variant="flat"
              color="primary"
              size="small"
              @click="goToWardrobe"
            >
              Go to Wardrobe
            </v-btn>
          </div>
        </v-alert>

        <v-alert
          v-if="statusLoaded && aiConfigured && !hasPhysiquePhoto"
          type="info"
          variant="tonal"
          icon="mdi-account-outline"
          class="mb-4"
        >
          <div class="d-flex flex-wrap align-center justify-space-between ga-2">
            <div>
              <div class="font-weight-semibold">Want virtual try-on previews?</div>
              <div class="text-body-2">
                Upload a full-body physique photo to see generated outfits styled on you.
              </div>
            </div>
            <v-btn
              variant="outlined"
              color="primary"
              size="small"
              prepend-icon="mdi-upload-outline"
              @click="goToPhysique"
            >
              Upload Photo
            </v-btn>
          </div>
        </v-alert>

        <v-alert
          v-if="errorMessage"
          type="error"
          variant="tonal"
          class="mb-4"
          closable
          @click:close="errorMessage = ''"
        >
          {{ errorMessage }}
        </v-alert>

        <!-- Loading State -->
        <div
          v-if="aiStore.generating"
          class="d-flex flex-column align-center justify-center text-center py-12 px-4 dd-fade-up"
        >
          <div class="dd-ai-orb mb-6">
            <v-icon icon="mdi-auto-fix" color="white" size="34" />
          </div>
          <div class="text-h6 font-weight-semibold mb-2">
            Curating your outfit{{ includePreview ? ' & generating try-on preview' : '' }}...
          </div>
          <div class="text-body-2 text-medium-emphasis" style="max-width: 420px;">
            {{
              includePreview
                ? 'This may take 15–30 seconds while Google AI selects pieces from your closet and renders a virtual try-on.'
                : 'Selecting the best matching pieces from your wardrobe...'
            }}
          </div>
        </div>

        <!-- Result View -->
        <div v-else-if="aiStore.activeOutfit" class="dd-fade-up">
          <div class="d-flex flex-wrap align-start justify-space-between ga-3 mb-4">
            <div>
              <v-chip size="small" color="primary" variant="tonal" prepend-icon="mdi-creation-outline" class="mb-2">
                Suggested Outfit
              </v-chip>
              <h3 class="text-h5 font-weight-bold">
                {{ aiStore.activeOutfit.title }}
              </h3>
              <div class="text-caption text-medium-emphasis mt-1">
                Prompt: “{{ aiStore.activeOutfit.prompt }}”
              </div>
            </div>
          </div>

          <v-alert
            v-if="aiStore.activeOutfit.preview_warning"
            type="warning"
            variant="tonal"
            density="compact"
            class="mb-4"
          >
            {{ aiStore.activeOutfit.preview_warning }}
          </v-alert>

          <v-row>
            <!-- Virtual Try-On Preview Image -->
            <v-col
              v-if="aiStore.activeOutfit.preview_image_url"
              cols="12"
              md="5"
            >
              <v-card class="dd-card dd-border-subtle overflow-hidden bg-surface-variant">
                <v-img
                  :src="aiStore.activeOutfit.preview_image_url"
                  :alt="`Virtual try-on preview for ${aiStore.activeOutfit.title}`"
                  aspect-ratio="0.75"
                  cover
                >
                  <template #placeholder>
                    <div class="d-flex align-center justify-center fill-height">
                      <v-progress-circular indeterminate color="primary" size="32" />
                    </div>
                  </template>
                </v-img>
                <div class="px-3 py-2 text-caption text-medium-emphasis d-flex align-center ga-1">
                  <v-icon icon="mdi-auto-fix" size="14" color="primary" />
                  <span>AI virtual try-on preview</span>
                </div>
              </v-card>
            </v-col>

            <!-- Styling Notes & Proposed Items -->
            <v-col cols="12" :md="aiStore.activeOutfit.preview_image_url ? 7 : 12">
              <v-card color="surface-variant" variant="flat" class="dd-card dd-inset-card pa-4 mb-4">
                <div class="text-overline font-weight-bold text-primary mb-1">
                  Styling Notes
                </div>
                <p class="text-body-2 mb-0 dd-pre-wrap">
                  {{ aiStore.activeOutfit.styling_notes }}
                </p>
              </v-card>

              <div class="text-subtitle-2 font-weight-semibold mb-3">
                Pieces from your wardrobe ({{ aiStore.activeOutfit.items?.length || 0 }})
              </div>

              <v-row dense>
                <v-col
                  v-for="piece in aiStore.activeOutfit.items"
                  :key="piece.id"
                  cols="6"
                  sm="4"
                >
                  <v-card color="surface" class="dd-card dd-border-subtle overflow-hidden h-100">
                    <v-img
                      :src="piece.image_url"
                      :alt="piece.name"
                      aspect-ratio="0.9"
                      cover
                      class="bg-surface-variant"
                    />
                    <div class="pa-2">
                      <div class="text-caption font-weight-semibold text-truncate">
                        {{ piece.name }}
                      </div>
                      <div class="d-flex align-center ga-1 text-caption text-medium-emphasis">
                        <span
                          class="dd-color-dot"
                          style="width: 9px; height: 9px;"
                          :style="getColorSwatchStyle(piece.color)"
                        />
                        <span class="text-truncate">{{ formatLabel(piece.category) }}</span>
                      </div>
                    </div>
                  </v-card>
                </v-col>
              </v-row>
            </v-col>
          </v-row>
        </div>

        <!-- Prompt Composer View -->
        <div v-else>
          <v-textarea
            v-model="prompt"
            label="What are you dressing for?"
            placeholder="Describe the occasion, weather, vibe, or a piece you'd like to wear..."
            rows="3"
            auto-grow
            counter="400"
            maxlength="400"
            class="mb-3"
            :disabled="!canSubmitBase"
            @keydown.ctrl.enter.prevent="generateOutfit"
            @keydown.meta.enter.prevent="generateOutfit"
          />

          <div class="mb-4">
            <div class="text-caption font-weight-semibold text-medium-emphasis mb-2">
              Quick ideas
            </div>
            <div class="d-flex flex-wrap ga-2">
              <v-chip
                v-for="suggestion in AI_QUICK_PROMPTS"
                :key="suggestion"
                size="small"
                variant="tonal"
                color="primary"
                class="cursor-pointer"
                :disabled="!canSubmitBase"
                @click="applyQuickPrompt(suggestion)"
              >
                {{ suggestion }}
              </v-chip>
            </div>
          </div>

          <v-card color="surface-variant" variant="flat" class="dd-card dd-inset-card px-4 py-3">
            <v-switch
              v-model="includePreview"
              color="primary"
              inset
              hide-details
              :disabled="!hasPhysiquePhoto || !canSubmitBase"
            >
              <template #label>
                <div>
                  <div class="text-body-2 font-weight-semibold">
                    Generate virtual try-on preview photo
                  </div>
                  <div class="text-caption text-medium-emphasis">
                    {{
                      hasPhysiquePhoto
                        ? 'Uses your physique photo to render an AI preview of the outfit.'
                        : 'Upload a physique photo first to enable virtual try-on previews.'
                    }}
                  </div>
                </div>
              </template>
            </v-switch>

            <v-expand-transition>
              <div v-if="includePreview && hasPhysiquePhoto" class="pt-3 mt-3 border-t">
                <v-switch
                  v-model="plainBackground"
                  color="primary"
                  inset
                  hide-details
                  :disabled="!canSubmitBase"
                >
                  <template #label>
                    <div>
                      <div class="text-body-2 font-weight-semibold">
                        Plain white background
                      </div>
                      <div class="text-caption text-medium-emphasis">
                        {{
                          plainBackground
                            ? 'Renders a clean studio lookbook shot on a pure white backdrop.'
                            : 'Off: places you in a realistic setting matching the occasion.'
                        }}
                      </div>
                    </div>
                  </template>
                </v-switch>
              </div>
            </v-expand-transition>
          </v-card>
        </div>
      </v-card-text>

      <v-divider />

      <v-card-actions class="px-5 py-4 flex-wrap justify-space-between ga-2">
        <template v-if="aiStore.activeOutfit && !aiStore.generating">
          <v-btn
            variant="text"
            prepend-icon="mdi-refresh"
            @click="resetToPrompt"
          >
            Try Another Prompt
          </v-btn>
          <div class="d-flex ga-2">
            <v-btn
              variant="outlined"
              color="primary"
              prepend-icon="mdi-history"
              @click="goToOutfits"
            >
              View All Saved Outfits
            </v-btn>
            <v-btn
              color="primary"
              variant="flat"
              @click="aiStore.closeDialog()"
            >
              Done
            </v-btn>
          </div>
        </template>

        <template v-else>
          <v-btn
            variant="text"
            prepend-icon="mdi-history"
            :disabled="aiStore.generating"
            @click="goToOutfits"
          >
            Saved Outfits
          </v-btn>
          <div class="d-flex ga-2">
            <v-btn
              variant="text"
              :disabled="aiStore.generating"
              @click="aiStore.closeDialog()"
            >
              Cancel
            </v-btn>
            <v-btn
              variant="flat"
              rounded="pill"
              class="dd-gradient-btn px-6"
              prepend-icon="mdi-auto-fix"
              :loading="aiStore.generating"
              :disabled="!canSubmit"
              @click="generateOutfit"
            >
              Style Me
            </v-btn>
          </div>
        </template>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useDisplay } from 'vuetify'
import {
  AI_QUICK_PROMPTS,
  formatLabel,
  getColorSwatchStyle,
} from '@/constants/wardrobe'
import { extractErrorMessage } from '@/api/client'
import { useAiStore } from '@/stores/ai'
import { useUiStore } from '@/stores/ui'

const router = useRouter()
const { smAndDown } = useDisplay()
const aiStore = useAiStore()
const uiStore = useUiStore()

const prompt = ref('')
const includePreview = ref(false)
const plainBackground = ref(false)
const errorMessage = ref('')

const statusLoaded = computed(() => Boolean(aiStore.status))
const aiConfigured = computed(() => Boolean(aiStore.status?.configured))
const hasPhysiquePhoto = computed(() => Boolean(aiStore.status?.has_physique_photo))
const wardrobeCount = computed(() => aiStore.status?.wardrobe_count ?? 0)
const wardrobeEmpty = computed(() => statusLoaded.value && wardrobeCount.value === 0)

const canSubmitBase = computed(() => {
  if (!statusLoaded.value) return true
  return aiConfigured.value && !wardrobeEmpty.value
})

const canSubmit = computed(() => {
  return canSubmitBase.value && Boolean(prompt.value.trim()) && !aiStore.generating
})

watch(
  () => aiStore.status,
  (status) => {
    if (status) {
      includePreview.value = Boolean(status.has_physique_photo)
    }
  },
  { immediate: true },
)

watch(
  () => aiStore.dialogOpen,
  (open) => {
    if (open) {
      errorMessage.value = ''
      if (aiStore.status) {
        includePreview.value = Boolean(aiStore.status.has_physique_photo)
      }
    }
  },
)

function onDialogModelUpdate(val) {
  if (!val && !aiStore.generating) {
    aiStore.closeDialog()
  }
}

function applyQuickPrompt(text) {
  prompt.value = text
}

function resetToPrompt() {
  aiStore.clearActiveOutfit()
  errorMessage.value = ''
}

function goToPhysique() {
  aiStore.closeDialog()
  router.push('/physique')
}

function goToWardrobe() {
  aiStore.closeDialog()
  router.push('/')
}

function goToOutfits() {
  aiStore.closeDialog()
  router.push('/outfits')
}

async function generateOutfit() {
  if (!canSubmit.value) return
  errorMessage.value = ''
  try {
    await aiStore.suggestOutfit({
      prompt: prompt.value,
      include_preview: includePreview.value && hasPhysiquePhoto.value,
      plain_background: Boolean(
        includePreview.value && hasPhysiquePhoto.value && plainBackground.value,
      ),
    })
    uiStore.showSuccess('Outfit curated and saved!')
  } catch (err) {
    errorMessage.value = extractErrorMessage(
      err,
      'Could not generate an outfit suggestion right now. Please try again.',
    )
  }
}
</script>
