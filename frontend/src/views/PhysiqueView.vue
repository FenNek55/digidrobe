<template>
  <v-container class="dd-page-container py-6 px-4 px-sm-6 pb-16" fluid>
    <div class="mb-6">
      <h1 class="text-h4 font-weight-bold text-high-emphasis">Physique Photo</h1>
      <p class="text-body-2 text-medium-emphasis mt-1 mb-0">
        Add a full-body reference photo so the AI Stylist can generate realistic virtual try-on previews.
      </p>
    </div>

    <v-row>
      <!-- Photo Preview & Upload Column -->
      <v-col cols="12" md="6">
        <v-card color="surface" class="dd-card dd-glass dd-border-subtle pa-5">
          <input
            ref="fileInputRef"
            type="file"
            accept="image/*"
            class="d-none"
            @change="onFileSelected"
          />

          <div class="rounded-xl overflow-hidden bg-surface-variant mb-4 position-relative" style="min-height: 380px;">
            <v-img
              v-if="displayImageUrl"
              :src="displayImageUrl"
              alt="Your physique reference photo"
              aspect-ratio="0.75"
              max-height="500"
              cover
            >
              <template #placeholder>
                <div class="d-flex align-center justify-center fill-height">
                  <v-progress-circular indeterminate color="primary" />
                </div>
              </template>
            </v-img>

            <div
              v-else
              class="d-flex flex-column align-center justify-center text-center pa-8"
              style="min-height: 380px;"
            >
              <v-avatar color="primary" variant="tonal" size="88" class="mb-4">
                <v-icon icon="mdi-human-male-height" size="48" />
              </v-avatar>
              <div class="text-h6 font-weight-semibold mb-1">No physique photo yet</div>
              <p class="text-body-2 text-medium-emphasis mb-0" style="max-width: 300px;">
                Upload a full-body photo to unlock AI virtual try-on previews of your outfits.
              </p>
            </div>
          </div>

          <v-alert
            v-if="errorMessage"
            type="error"
            variant="tonal"
            density="compact"
            class="mb-4"
            closable
            @click:close="errorMessage = ''"
          >
            {{ errorMessage }}
          </v-alert>

          <div v-if="selectedFile" class="mb-4">
            <v-alert type="info" variant="tonal" density="compact" class="mb-3">
              Ready to upload: <strong>{{ selectedFile.name }}</strong>
            </v-alert>
            <div class="d-flex flex-wrap ga-2">
              <v-btn
                color="primary"
                variant="flat"
                prepend-icon="mdi-cloud-upload-outline"
                :loading="uploading"
                @click="handleUpload"
              >
                Save Photo
              </v-btn>
              <v-btn
                variant="text"
                :disabled="uploading"
                @click="cancelSelection"
              >
                Cancel
              </v-btn>
            </div>
          </div>

          <div v-else class="d-flex flex-wrap align-center ga-2">
            <v-btn
              color="primary"
              variant="flat"
              prepend-icon="mdi-camera-plus-outline"
              @click="triggerFilePicker"
            >
              {{ authStore.user?.has_physique_photo ? 'Replace Photo' : 'Upload Photo' }}
            </v-btn>

            <v-btn
              v-if="authStore.user?.has_physique_photo"
              color="error"
              variant="outlined"
              prepend-icon="mdi-trash-can-outline"
              @click="deleteDialogOpen = true"
            >
              Remove
            </v-btn>
          </div>

          <div
            v-if="authStore.user?.physique_updated_at"
            class="text-caption text-medium-emphasis mt-4"
          >
            Last updated {{ formatRelativeDate(authStore.user.physique_updated_at) }}
          </div>
        </v-card>
      </v-col>

      <!-- Tips & Privacy Column -->
      <v-col cols="12" md="6">
        <v-card color="surface" class="dd-card dd-glass dd-border-subtle pa-5 mb-4">
          <div class="d-flex align-center ga-2 mb-4">
            <v-icon icon="mdi-lightbulb-on-outline" color="primary" />
            <h2 class="text-h6 font-weight-semibold">Tips for the best try-on results</h2>
          </div>

          <v-list class="bg-transparent pa-0" lines="two">
            <v-list-item
              v-for="tip in photoTips"
              :key="tip.title"
              class="px-0"
            >
              <template #prepend>
                <v-avatar color="primary" variant="tonal" size="38" class="mr-3">
                  <v-icon :icon="tip.icon" size="20" />
                </v-avatar>
              </template>
              <v-list-item-title class="text-body-2 font-weight-semibold">
                {{ tip.title }}
              </v-list-item-title>
              <v-list-item-subtitle class="text-caption">
                {{ tip.description }}
              </v-list-item-subtitle>
            </v-list-item>
          </v-list>
        </v-card>

        <v-card color="surface-variant" variant="flat" class="dd-card dd-inset-card pa-5">
          <div class="d-flex align-start ga-3">
            <v-avatar size="40" class="dd-gradient-bg">
              <v-icon icon="mdi-shield-lock-outline" color="white" size="21" />
            </v-avatar>
            <div>
              <h3 class="text-subtitle-1 font-weight-semibold mb-1">Local &amp; private storage</h3>
              <p class="text-body-2 text-medium-emphasis mb-0">
                Your photo is stored privately on your Digidrobe server with EXIF metadata automatically stripped on upload. It is only sent to Google AI Studio when you explicitly request a virtual try-on preview.
              </p>
            </div>
          </div>
        </v-card>
      </v-col>
    </v-row>

    <ConfirmDialog
      v-model="deleteDialogOpen"
      title="Remove physique photo?"
      message="Your reference photo will be permanently deleted from your local server. You can upload a new one anytime."
      confirm-text="Remove"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </v-container>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import { useAiStore } from '@/stores/ai'
import { extractErrorMessage } from '@/api/client'
import { formatRelativeDate, validateImageFile } from '@/constants/wardrobe'
import ConfirmDialog from '@/components/ConfirmDialog.vue'

const authStore = useAuthStore()
const uiStore = useUiStore()
const aiStore = useAiStore()

const fileInputRef = ref(null)
const selectedFile = ref(null)
const localPreviewUrl = ref('')
const uploading = ref(false)
const deleting = ref(false)
const deleteDialogOpen = ref(false)
const errorMessage = ref('')

const photoTips = [
  {
    icon: 'mdi-human-male',
    title: 'Show your full body',
    description: 'Stand back so your head through shoes are clearly visible in the frame.',
  },
  {
    icon: 'mdi-white-balance-sunny',
    title: 'Use bright, even lighting',
    description: 'Natural daylight facing you avoids harsh shadows and keeps colors true.',
  },
  {
    icon: 'mdi-wall',
    title: 'Plain, uncluttered background',
    description: 'A neutral wall helps the AI cleanly dress and render outfits on your silhouette.',
  },
  {
    icon: 'mdi-tshirt-crew-outline',
    title: 'Wear fitted, neutral basics',
    description: 'Simple fitted clothing helps preserve natural proportions for virtual try-on.',
  },
]

const displayImageUrl = computed(() => localPreviewUrl.value || authStore.physiqueImageUrl)

function revokePreview() {
  if (localPreviewUrl.value) {
    URL.revokeObjectURL(localPreviewUrl.value)
    localPreviewUrl.value = ''
  }
}

function triggerFilePicker() {
  fileInputRef.value?.click()
}

function onFileSelected(event) {
  errorMessage.value = ''
  const file = event.target?.files?.[0]
  if (!file) return

  const err = validateImageFile(file)
  if (err) {
    errorMessage.value = err
    if (fileInputRef.value) fileInputRef.value.value = ''
    return
  }

  revokePreview()
  selectedFile.value = file
  localPreviewUrl.value = URL.createObjectURL(file)
}

function cancelSelection() {
  revokePreview()
  selectedFile.value = null
  errorMessage.value = ''
  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}

async function handleUpload() {
  if (!selectedFile.value) return
  uploading.value = true
  errorMessage.value = ''
  try {
    await authStore.uploadPhysique(selectedFile.value)
    cancelSelection()
    uiStore.showSuccess('Physique photo saved!')
    aiStore.fetchStatus().catch(() => {})
  } catch (err) {
    errorMessage.value = extractErrorMessage(err, 'Failed to upload photo. Please try again.')
  } finally {
    uploading.value = false
  }
}

async function confirmDelete() {
  deleting.value = true
  try {
    await authStore.deletePhysique()
    deleteDialogOpen.value = false
    uiStore.showSuccess('Physique photo removed.')
    aiStore.fetchStatus().catch(() => {})
  } catch (err) {
    uiStore.showError(extractErrorMessage(err, 'Failed to remove photo.'))
  } finally {
    deleting.value = false
  }
}

onBeforeUnmount(() => {
  revokePreview()
})
</script>
