import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import apiClient from '@/api/client'

function createDefaultFilters() {
  return {
    search: '',
    category: null,
    color: null,
    season: null,
    favorite: false,
    sort: 'newest',
  }
}

export const useWardrobeStore = defineStore('wardrobe', () => {
  const items = ref([])
  const total = ref(0)
  const filters = ref(createDefaultFilters())
  const availableFilters = ref({
    categories: [],
    colors: [],
    seasons: [],
  })
  const loading = ref(false)
  const loadedOnce = ref(false)

  const hasActiveFilters = computed(() => {
    const f = filters.value
    return Boolean(
      (f.search && f.search.trim()) ||
        f.category ||
        f.color ||
        f.season ||
        f.favorite,
    )
  })

  function buildQueryParams() {
    const f = filters.value
    const params = {}
    if (f.search && f.search.trim()) params.search = f.search.trim()
    if (f.category) params.category = f.category
    if (f.color) params.color = f.color
    if (f.season) params.season = f.season
    if (f.favorite) params.favorite = 'true'
    if (f.sort) params.sort = f.sort
    return params
  }

  async function fetchItems() {
    loading.value = true
    try {
      const { data } = await apiClient.get('/wardrobe', {
        params: buildQueryParams(),
      })
      items.value = Array.isArray(data?.items) ? data.items : []
      total.value = typeof data?.total === 'number' ? data.total : items.value.length
      if (data?.filters) {
        availableFilters.value = {
          categories: data.filters.categories || [],
          colors: data.filters.colors || [],
          seasons: data.filters.seasons || [],
        }
      }
      loadedOnce.value = true
      return items.value
    } finally {
      loading.value = false
    }
  }

  async function createItem(formData) {
    const { data } = await apiClient.post('/wardrobe', formData)
    await fetchItems()
    return data
  }

  async function analyzeItemPhoto(file) {
    const formData = new FormData()
    formData.append('image', file)
    const { data } = await apiClient.post('/wardrobe/analyze', formData)
    return data
  }

  async function updateItem(id, formData) {
    const { data } = await apiClient.put(`/wardrobe/${encodeURIComponent(id)}`, formData)
    await fetchItems()
    return data
  }

  async function toggleFavorite(id) {
    const { data } = await apiClient.patch(`/wardrobe/${encodeURIComponent(id)}/favorite`)
    const idx = items.value.findIndex((item) => item.id === id)
    if (idx !== -1) {
      if (filters.value.favorite && !data.is_favorite) {
        items.value.splice(idx, 1)
        total.value = Math.max(0, total.value - 1)
      } else {
        items.value[idx] = data
      }
    }
    return data
  }

  async function deleteItem(id) {
    await apiClient.delete(`/wardrobe/${encodeURIComponent(id)}`)
    const idx = items.value.findIndex((item) => item.id === id)
    if (idx !== -1) {
      items.value.splice(idx, 1)
      total.value = Math.max(0, total.value - 1)
    }
    await fetchItems()
  }

  function resetFilters() {
    filters.value = createDefaultFilters()
  }

  function clearState() {
    items.value = []
    total.value = 0
    filters.value = createDefaultFilters()
    availableFilters.value = {
      categories: [],
      colors: [],
      seasons: [],
    }
    loadedOnce.value = false
  }

  return {
    items,
    total,
    filters,
    availableFilters,
    loading,
    loadedOnce,
    hasActiveFilters,
    fetchItems,
    createItem,
    analyzeItemPhoto,
    updateItem,
    toggleFavorite,
    deleteItem,
    resetFilters,
    clearState,
  }
})
