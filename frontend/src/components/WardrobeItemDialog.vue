<template>
  <v-dialog
    :model-value="modelValue"
    :fullscreen="smAndDown"
    max-width="760"
    persistent
    scrollable
    @update:model-value="handleDialogToggle"
  >
    <v-card color="surface" class="dd-card">
      <v-card-title class="d-flex align-center justify-space-between px-5 py-4 border-b">
        <div class="d-flex align-center ga-2">
          <v-icon :icon="isEdit ? 'mdi-pencil-outline' : 'mdi-plus-box-outline'" color="primary" />
          <span class="text-h6 font-weight-semibold">
            {{ isEdit ? 'Edit Clothing Item' : 'Add Clothing Item' }}
          </span>
        </div>
        <v-btn
          icon="mdi-close"
          variant="text"
          size="small"
          :disabled="saving"
          aria-label="Close dialog"
          @click="closeDialog"
        />
      </v-card-title>

      <v-card-text class="pa-5">
        <v-alert
          v-if="formError"
          type="error"
          variant="tonal"
          class="mb-4"
          closable
          @click:close="formError = ''"
        >
          {{ formError }}
        </v-alert>

        <v-form ref="formRef" @submit.prevent="handleSubmit">
          <v-row>
            <v-col cols="12" md="5">
              <div class="text-caption font-weight-semibold text-medium-emphasis mb-2">
                ITEM PHOTO {{ isEdit ? '(optional to replace)' : '*' }}
              </div>

              <input
                ref="fileInputRef"
                type="file"
                accept="image/*"
                class="d-none"
                @change="onFileSelected"
              />

              <div
                class="dd-upload-zone d-flex flex-column align-center justify-center text-center pa-3"
                :class="{ 'dd-upload-zone--active': isDragging }"
                style="min-height: 290px;"
                role="button"
                tabindex="0"
                aria-label="Upload clothing item photo"
                @click="triggerFilePicker"
                @keydown.enter.prevent="triggerFilePicker"
                @keydown.space.prevent="triggerFilePicker"
                @dragover.prevent="isDragging = true"
                @dragleave.prevent="isDragging = false"
                @drop.prevent="onFileDrop"
              >
                <template v-if="previewSrc">
                  <v-img
                    :src="previewSrc"
                    alt="Clothing item preview"
                    aspect-ratio="0.85"
                    cover
                    class="w-100 rounded-lg mb-2 bg-surface-variant"
                    max-height="240"
                  />
                  <div class="text-caption text-primary font-weight-medium">
                    Tap or drop a photo to replace
                  </div>
                </template>

                <template v-else>
                  <v-avatar color="primary" variant="tonal" size="56" class="mb-3">
                    <v-icon icon="mdi-camera-plus-outline" size="28" />
                  </v-avatar>
                  <div class="text-body-2 font-weight-medium mb-1">
                    Tap to upload or snap a photo
                  </div>
                  <div class="text-caption text-medium-emphasis">
                    JPEG, PNG, WebP or HEIC · max 10 MB
                  </div>
                  <div class="text-caption text-medium-emphasis mt-2">
                    On mobile, your camera or photo library will open directly.
                  </div>
                </template>
              </div>

              <div v-if="fileError" class="text-caption text-error mt-2">
                {{ fileError }}
              </div>
            </v-col>

            <v-col cols="12" md="7">
              <v-text-field
                v-model="form.name"
                label="Item name *"
                placeholder="e.g., Navy Merino Crewneck"
                :rules="[rules.required, rules.max120]"
                class="mb-2"
              />

              <v-row dense>
                <v-col cols="12" sm="6">
                  <v-select
                    v-model="form.category"
                    :items="categoryItems"
                    label="Category *"
                    :rules="[rules.required]"
                    class="mb-2"
                  />
                </v-col>
                <v-col cols="12" sm="6">
                  <v-select
                    v-model="form.color"
                    :items="colorItems"
                    label="Primary color *"
                    :rules="[rules.required]"
                    class="mb-2"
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
                      <div class="d-flex align-center ga-2">
                        <span
                          class="dd-color-dot"
                          :style="getColorSwatchStyle(item.raw.value)"
                        />
                        <span>{{ item.raw.title }}</span>
                      </div>
                    </template>
                  </v-select>
                </v-col>

                <v-col cols="12" sm="6">
                  <v-select
                    v-model="form.season"
                    :items="seasonItems"
                    label="Season *"
                    :rules="[rules.required]"
                    class="mb-2"
                  />
                </v-col>
                <v-col cols="12" sm="6">
                  <v-select
                    v-model="form.occasion"
                    :items="occasionItems"
                    label="Occasion *"
                    :rules="[rules.required]"
                    class="mb-2"
                  />
                </v-col>

                <v-col cols="12" sm="6">
                  <v-text-field
                    v-model="form.brand"
                    label="Brand (optional)"
                    placeholder="e.g., Uniqlo"
                    :rules="[rules.max80]"
                    class="mb-2"
                  />
                </v-col>
                <v-col cols="12" sm="6">
                  <v-text-field
                    v-model="form.size"
                    label="Size (optional)"
                    placeholder="e.g., M, 32/30, 42"
                    :rules="[rules.max40]"
                    class="mb-2"
                  />
                </v-col>
              </v-row>

              <v-textarea
                v-model="form.description"
                label="Notes (optional)"
                placeholder="Material, fit, styling notes..."
                rows="3"
                auto-grow
                counter="500"
                :rules="[rules.max500]"
                class="mb-2"
              />

              <v-switch
                v-model="form.is_favorite"
                color="error"
                label="Mark as favorite"
                hide-details
                inset
              />
            </v-col>
          </v-row>
        </v-form>
      </v-card-text>

      <v-divider />

      <v-card-actions class="px-5 py-4 justify-end ga-2">
        <v-btn variant="text" :disabled="saving" @click="closeDialog">
          Cancel
        </v-btn>
        <v-btn
          color="primary"
          variant="flat"
          :loading="saving"
          prepend-icon="mdi-content-save-outline"
          @click="handleSubmit"
        >
          {{ isEdit ? 'Save Changes' : 'Add to Wardrobe' }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useDisplay } from 'vuetify'
import {
  CATEGORIES,
  COLORS,
  OCCASIONS,
  SEASONS,
  getColorSwatchStyle,
  toSelectItems,
  validateImageFile,
} from '@/constants/wardrobe'
import { extractErrorMessage } from '@/api/client'
import { useWardrobeStore } from '@/stores/wardrobe'
import { useUiStore } from '@/stores/ui'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  item: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const { smAndDown } = useDisplay()
const wardrobeStore = useWardrobeStore()
const uiStore = useUiStore()

const formRef = ref(null)
const fileInputRef = ref(null)
const selectedFile = ref(null)
const localPreviewUrl = ref('')
const isDragging = ref(false)
const saving = ref(false)
const fileError = ref('')
const formError = ref('')

const form = reactive({
  name: '',
  category: 't-shirt',
  color: 'black',
  season: 'all-season',
  occasion: 'casual',
  brand: '',
  size: '',
  description: '',
  is_favorite: false,
})

const categoryItems = toSelectItems(CATEGORIES)
const colorItems = toSelectItems(COLORS)
const seasonItems = toSelectItems(SEASONS)
const occasionItems = toSelectItems(OCCASIONS)

const isEdit = computed(() => Boolean(props.item?.id))
const previewSrc = computed(() => localPreviewUrl.value || props.item?.image_url || '')

const rules = {
  required: (v) => Boolean(v && String(v).trim()) || 'This field is required',
  max40: (v) => !v || String(v).length <= 40 || 'Max 40 characters',
  max80: (v) => !v || String(v).length <= 80 || 'Max 80 characters',
  max120: (v) => !v || String(v).length <= 120 || 'Max 120 characters',
  max500: (v) => !v || String(v).length <= 500 || 'Max 500 characters',
}

function revokePreview() {
  if (localPreviewUrl.value) {
    URL.revokeObjectURL(localPreviewUrl.value)
    localPreviewUrl.value = ''
  }
}

function resetForm() {
  revokePreview()
  selectedFile.value = null
  fileError.value = ''
  formError.value = ''
  isDragging.value = false

  if (props.item) {
    form.name = props.item.name || ''
    form.category = props.item.category || 'other'
    form.color = props.item.color || 'black'
    form.season = props.item.season || 'all-season'
    form.occasion = props.item.occasion || 'casual'
    form.brand = props.item.brand || ''
    form.size = props.item.size || ''
    form.description = props.item.description || ''
    form.is_favorite = Boolean(props.item.is_favorite)
  } else {
    form.name = ''
    form.category = 't-shirt'
    form.color = 'black'
    form.season = 'all-season'
    form.occasion = 'casual'
    form.brand = ''
    form.size = ''
    form.description = ''
    form.is_favorite = false
  }

  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      resetForm()
    } else {
      revokePreview()
    }
  },
)

watch(
  () => props.item,
  () => {
    if (props.modelValue) {
      resetForm()
    }
  },
)

function triggerFilePicker() {
  fileInputRef.value?.click()
}

function applyFile(file) {
  fileError.value = ''
  const err = validateImageFile(file)
  if (err) {
    fileError.value = err
    return
  }
  revokePreview()
  selectedFile.value = file
  localPreviewUrl.value = URL.createObjectURL(file)
}

function onFileSelected(event) {
  const file = event.target?.files?.[0]
  if (file) {
    applyFile(file)
  }
}

function onFileDrop(event) {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) {
    applyFile(file)
  }
}

function handleDialogToggle(val) {
  if (!val && !saving.value) {
    closeDialog()
  }
}

function closeDialog() {
  revokePreview()
  emit('update:modelValue', false)
}

async function handleSubmit() {
  formError.value = ''
  fileError.value = ''

  const { valid } = await formRef.value.validate()
  if (!valid) return

  if (!isEdit.value && !selectedFile.value) {
    fileError.value = 'Please upload a photo of this clothing item.'
    return
  }

  const formData = new FormData()
  formData.append('name', form.name.trim())
  formData.append('category', form.category)
  formData.append('color', form.color)
  formData.append('season', form.season)
  formData.append('occasion', form.occasion)
  formData.append('brand', form.brand.trim())
  formData.append('size', form.size.trim())
  formData.append('description', form.description.trim())
  formData.append('is_favorite', form.is_favorite ? 'true' : 'false')
  if (selectedFile.value) {
    formData.append('image', selectedFile.value)
  }

  saving.value = true
  try {
    const saved = isEdit.value
      ? await wardrobeStore.updateItem(props.item.id, formData)
      : await wardrobeStore.createItem(formData)
    uiStore.showSuccess(isEdit.value ? 'Item updated.' : 'Item added to your wardrobe.')
    emit('saved', saved)
    closeDialog()
  } catch (err) {
    formError.value = extractErrorMessage(err, 'Failed to save item. Please try again.')
  } finally {
    saving.value = false
  }
}

onBeforeUnmount(() => {
  revokePreview()
})
</script>
