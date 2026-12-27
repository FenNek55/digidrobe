import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export function syncThemeColorMeta(isDark) {
  if (typeof document === 'undefined') return
  const meta = document.getElementById('dd-theme-color')
  if (meta) {
    meta.setAttribute('content', isDark ? '#0B1120' : '#F8FAFC')
  }
}

export function detectStandaloneMode() {
  if (typeof window === 'undefined') return false
  const mq = window.matchMedia?.('(display-mode: standalone)')?.matches
  const iosStandalone = window.navigator?.standalone === true
  return Boolean(mq || iosStandalone)
}

function measureEnvInsets() {
  if (typeof document === 'undefined' || !document.body) {
    return { top: 0, bottom: 0 }
  }
  const probe = document.createElement('div')
  probe.style.cssText =
    'position:fixed;top:0;left:0;width:0;height:0;visibility:hidden;pointer-events:none;' +
    'padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px);'
  document.body.appendChild(probe)
  const cs = window.getComputedStyle(probe)
  const top = Math.round(parseFloat(cs.paddingTop) || 0)
  const bottom = Math.round(parseFloat(cs.paddingBottom) || 0)
  document.body.removeChild(probe)
  return { top, bottom }
}

export const usePwaStore = defineStore('pwa', () => {
  const deferredPrompt = ref(null)
  const isStandalone = ref(false)
  const safeAreaTop = ref(0)
  const safeAreaBottom = ref(0)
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

  function updateStandaloneLayout() {
    if (typeof window === 'undefined' || typeof document === 'undefined') return
    const standalone = detectStandaloneMode()
    isStandalone.value = standalone

    const rootEl = document.documentElement
    const viewportMeta = document.querySelector('meta[name="viewport"]')

    if (standalone) {
      rootEl.classList.add('dd-pwa')
      if (viewportMeta) {
        viewportMeta.setAttribute(
          'content',
          'width=device-width, initial-scale=1.0, viewport-fit=cover',
        )
      }
      const insets = measureEnvInsets()
      safeAreaTop.value = insets.top
      safeAreaBottom.value = insets.bottom
      rootEl.style.setProperty('--dd-pwa-safe-top', `${insets.top}px`)
      rootEl.style.setProperty('--dd-pwa-safe-bottom', `${insets.bottom}px`)
    } else {
      // Regular browser tab (phone or desktop): use pure standard viewport & stock Vuetify layout
      rootEl.classList.remove('dd-pwa')
      if (viewportMeta) {
        viewportMeta.setAttribute('content', 'width=device-width, initial-scale=1.0')
      }
      safeAreaTop.value = 0
      safeAreaBottom.value = 0
      rootEl.style.setProperty('--dd-pwa-safe-top', '0px')
      rootEl.style.setProperty('--dd-pwa-safe-bottom', '0px')
    }
  }

  function initPwa() {
    if (initialized || typeof window === 'undefined') return
    initialized = true

    updateStandaloneLayout()
    if (isStandalone.value) {
      window.requestAnimationFrame(updateStandaloneLayout)
      window.addEventListener('load', updateStandaloneLayout, { once: true })
    }

    const mql = window.matchMedia?.('(display-mode: standalone)')
    if (mql?.addEventListener) {
      mql.addEventListener('change', updateStandaloneLayout)
    }
    window.addEventListener('resize', () => {
      if (isStandalone.value) {
        updateStandaloneLayout()
      }
    })
    window.addEventListener('orientationchange', () => {
      if (isStandalone.value) {
        setTimeout(updateStandaloneLayout, 120)
      }
    })

    window.addEventListener('beforeinstallprompt', (event) => {
      event.preventDefault()
      deferredPrompt.value = event
    })

    window.addEventListener('appinstalled', () => {
      deferredPrompt.value = null
      updateStandaloneLayout()
    })

    if ('serviceWorker' in navigator) {
      window.addEventListener('load', () => {
        navigator.serviceWorker
          .register('/sw.js', { scope: '/', updateViaCache: 'none' })
          .then((reg) => reg.update().catch(() => {}))
          .catch(() => {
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
    safeAreaTop,
    safeAreaBottom,
    isIos,
    iosGuideOpen,
    canPromptInstall,
    showInstallOption,
    initPwa,
    triggerInstall,
  }
})
