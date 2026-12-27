import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export function syncThemeColorMeta(isDark) {
  if (typeof document === 'undefined') return
  const meta = document.getElementById('dd-theme-color')
  if (meta) {
    meta.setAttribute('content', isDark ? '#0B1120' : '#F8FAFC')
  }
}

export const usePwaStore = defineStore('pwa', () => {
  const deferredPrompt = ref(null)
  const isStandalone = ref(false)
  const iosGuideOpen = ref(false)
  let initialized = false

  const isIos = computed(() => {
    if (typeof navigator === 'undefined') return false
    const ua = navigator.userAgent || ''
    return /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
  })

  const canPromptInstall = computed(() => Boolean(deferredPrompt.value))
  const showInstallOption = computed(
    () => !isStandalone.value && (canPromptInstall.value || isIos.value),
  )

  function checkStandalone() {
    if (typeof window === 'undefined') return
    const mq = window.matchMedia?.('(display-mode: standalone)')?.matches
    const iosStandalone = window.navigator?.standalone === true
    isStandalone.value = Boolean(mq || iosStandalone)
  }

  function initPwa() {
    if (initialized || typeof window === 'undefined') return
    initialized = true

    checkStandalone()
    const mql = window.matchMedia?.('(display-mode: standalone)')
    if (mql?.addEventListener) {
      mql.addEventListener('change', checkStandalone)
    }

    window.addEventListener('beforeinstallprompt', (event) => {
      event.preventDefault()
      deferredPrompt.value = event
    })

    window.addEventListener('appinstalled', () => {
      deferredPrompt.value = null
      isStandalone.value = true
    })

    if ('serviceWorker' in navigator) {
      window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {
          // Ignore registration errors in dev or untrusted-cert environments
        })
      })
    }
  }

  async function triggerInstall() {
    if (deferredPrompt.value) {
      const promptEvent = deferredPrompt.value
      deferredPrompt.value = null
      try {
        await promptEvent.prompt()
      } catch {
        // User dismissed prompt
      }
      return
    }
    if (isIos.value) {
      iosGuideOpen.value = true
    }
  }

  return {
    isStandalone,
    isIos,
    iosGuideOpen,
    canPromptInstall,
    showInstallOption,
    initPwa,
    triggerInstall,
  }
})
