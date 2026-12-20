import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createVuetify } from 'vuetify'
import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'
import '@/styles/main.css'

import App from './App.vue'
import router from './router'
import { configureApiClient } from './api/client'
import { useAuthStore } from './stores/auth'

const THEME_STORAGE_KEY = 'digidrobe_theme'

function getInitialTheme() {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') {
      return saved
    }
  } catch {
    // Ignore storage access errors
  }
  return 'light'
}

const vuetify = createVuetify({
  theme: {
    defaultTheme: getInitialTheme(),
    themes: {
      light: {
        dark: false,
        colors: {
          background: '#F8FAFC',
          surface: '#FFFFFF',
          'surface-variant': '#F1F5F9',
          primary: '#4F46E5',
          secondary: '#64748B',
          accent: '#8B5CF6',
          error: '#F43F5E',
          warning: '#F59E0B',
          info: '#0EA5E9',
          success: '#10B981',
          'on-background': '#0F172A',
          'on-surface': '#0F172A',
        },
      },
      dark: {
        dark: true,
        colors: {
          background: '#0B1120',
          surface: '#111827',
          'surface-variant': '#1E293B',
          primary: '#818CF8',
          secondary: '#94A3B8',
          accent: '#A78BFA',
          error: '#FB7185',
          warning: '#FBBF24',
          info: '#38BDF8',
          success: '#34D399',
          'on-background': '#F1F5F9',
          'on-surface': '#F1F5F9',
        },
      },
    },
  },
  defaults: {
    VCard: {
      rounded: 'xl',
      elevation: 0,
    },
    VBtn: {
      rounded: 'lg',
    },
    VTextField: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg',
    },
    VSelect: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg',
    },
    VTextarea: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg',
    },
  },
})

const pinia = createPinia()
const app = createApp(App)

app.use(pinia)
app.use(router)
app.use(vuetify)

const authStore = useAuthStore(pinia)
configureApiClient({
  getCsrfToken: () => authStore.csrfToken,
  onUnauthorized: () => {
    authStore.clearSession()
    if (router.currentRoute.value.path !== '/login') {
      router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
    }
  },
})

app.mount('#app')
