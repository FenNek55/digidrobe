import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUiStore = defineStore('ui', () => {
  const snackbar = ref({
    show: false,
    message: '',
    color: 'primary',
    timeout: 3600,
    icon: 'mdi-information-outline',
  })

  function show(message, color = 'primary', icon = 'mdi-information-outline', timeout = 3600) {
    snackbar.value = {
      show: true,
      message,
      color,
      icon,
      timeout,
    }
  }

  function showSuccess(message, timeout = 3200) {
    show(message, 'success', 'mdi-check-circle-outline', timeout)
  }

  function showError(message, timeout = 4800) {
    show(message, 'error', 'mdi-alert-circle-outline', timeout)
  }

  function showInfo(message, timeout = 3600) {
    show(message, 'info', 'mdi-information-outline', timeout)
  }

  function hide() {
    snackbar.value.show = false
  }

  return {
    snackbar,
    showSuccess,
    showError,
    showInfo,
    hide,
  }
})
