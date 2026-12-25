import { defineStore } from 'pinia'
import { ref } from 'vue'
import apiClient from '@/api/client'

export const useAiStore = defineStore('ai', () => {
  const status = ref(null)
  const statusLoading = ref(false)
  const outfits = ref([])
  const outfitsLoading = ref(false)
  const activeOutfit = ref(null)
  const generating = ref(false)
  const dialogOpen = ref(false)

  async function fetchStatus() {
    statusLoading.value = true
    try {
      const { data } = await apiClient.get('/ai/status')
      status.value = data
      return data
    } finally {
      statusLoading.value = false
    }
  }

  async function fetchOutfits() {
    outfitsLoading.value = true
    try {
      const { data } = await apiClient.get('/ai/outfits')
      outfits.value = Array.isArray(data) ? data : []
      return outfits.value
    } finally {
      outfitsLoading.value = false
    }
  }

  async function suggestOutfit({ prompt, include_preview, plain_background = false }) {
    generating.value = true
    try {
      const { data } = await apiClient.post('/ai/suggest', {
        prompt: prompt.trim(),
        include_preview: Boolean(include_preview),
        plain_background: Boolean(plain_background),
      })
      activeOutfit.value = data
      outfits.value = [data, ...outfits.value.filter((o) => o.id !== data.id)]
      return data
    } finally {
      generating.value = false
    }
  }

  async function deleteOutfit(id) {
    await apiClient.delete(`/ai/outfits/${encodeURIComponent(id)}`)
    outfits.value = outfits.value.filter((o) => o.id !== id)
    if (activeOutfit.value?.id === id) {
      activeOutfit.value = null
    }
  }

  function openDialog(initialOutfit = null) {
    activeOutfit.value = initialOutfit
    dialogOpen.value = true
    fetchStatus().catch(() => {
      // Status banner will handle missing data gracefully
    })
  }

  function closeDialog() {
    dialogOpen.value = false
  }

  function clearActiveOutfit() {
    activeOutfit.value = null
  }

  function clearState() {
    status.value = null
    outfits.value = []
    activeOutfit.value = null
    generating.value = false
    dialogOpen.value = false
  }

  return {
    status,
    statusLoading,
    outfits,
    outfitsLoading,
    activeOutfit,
    generating,
    dialogOpen,
    fetchStatus,
    fetchOutfits,
    suggestOutfit,
    deleteOutfit,
    openDialog,
    closeDialog,
    clearActiveOutfit,
    clearState,
  }
})
