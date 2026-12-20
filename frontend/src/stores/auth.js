import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import apiClient from '@/api/client'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const csrfToken = ref('')
  const initialized = ref(false)
  const loading = ref(false)

  const isAuthenticated = computed(() => Boolean(user.value))

  const physiqueImageUrl = computed(() => {
    if (!user.value?.has_physique_photo) return null
    const stamp = encodeURIComponent(user.value.physique_updated_at || '')
    return `/api/files/physique?v=${stamp}`
  })

  const displayName = computed(() => {
    if (!user.value) return ''
    return user.value.display_name || user.value.username || ''
  })

  const initials = computed(() => {
    const name = displayName.value.trim()
    if (!name) return '?'
    const parts = name.split(/\s+/).filter(Boolean)
    if (parts.length >= 2) {
      return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
    }
    return name.slice(0, 2).toUpperCase()
  })

  function setSession(payload) {
    user.value = payload?.user || null
    csrfToken.value = payload?.csrf_token || ''
  }

  function clearSession() {
    user.value = null
    csrfToken.value = ''
  }

  async function fetchMe() {
    try {
      const { data } = await apiClient.get('/auth/me')
      setSession(data)
      return user.value
    } catch {
      clearSession()
      return null
    } finally {
      initialized.value = true
    }
  }

  async function login({ identifier, password }) {
    loading.value = true
    try {
      const { data } = await apiClient.post('/auth/login', {
        identifier: identifier.trim(),
        password,
      })
      setSession(data)
      initialized.value = true
      return data.user
    } finally {
      loading.value = false
    }
  }

  async function register({ username, email, password, display_name, invite_code }) {
    loading.value = true
    try {
      const payload = {
        username: username.trim(),
        email: email.trim(),
        password,
      }
      if (display_name && display_name.trim()) {
        payload.display_name = display_name.trim()
      }
      if (invite_code && invite_code.trim()) {
        payload.invite_code = invite_code.trim()
      }
      const { data } = await apiClient.post('/auth/register', payload)
      setSession(data)
      initialized.value = true
      return data.user
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    try {
      if (user.value) {
        await apiClient.post('/auth/logout')
      }
    } finally {
      clearSession()
    }
  }

  async function uploadPhysique(file) {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await apiClient.post('/profile/physique', formData)
    user.value = data
    return data
  }

  async function deletePhysique() {
    const { data } = await apiClient.delete('/profile/physique')
    user.value = data
    return data
  }

  return {
    user,
    csrfToken,
    initialized,
    loading,
    isAuthenticated,
    physiqueImageUrl,
    displayName,
    initials,
    clearSession,
    fetchMe,
    login,
    register,
    logout,
    uploadPhysique,
    deletePhysique,
  }
})
