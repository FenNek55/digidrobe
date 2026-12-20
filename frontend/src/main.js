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
          background: '#F7F6F3',
          surface: '#FFFFFF',
          'surface-variant': '#EFECE6',
          primary: '#2E5A4C',
          secondary: '#5C6F68',
          accent: '#C48B5C',
          error: '#B3403F',
          warning: '#B87A28',
          info: '#3E6B89',
          success: '#2E7D5B',
          'on-background': '#1F2421',
          'on-surface': '#1F2421',
        },
      },
      dark: {
        dark: true,
        colors: {
          background: '#121417',
          surface: '#1C1F24',
          'surface-variant': '#262B33',
          primary: '#6FA896',
          secondary: '#8FA39C',
          accent: '#D49E6E',
          error: '#E06C6B',
          warning: '#E0A84C',
          info: '#6FA3C7',
          success: '#63B38E',
          'on-background': '#ECEEEA',
          'on-surface': '#ECEEEA',
        },
      },
    },
  },
  defaults: {
    VCard: {
      rounded: 'lg',
      elevation: 0,
    },
    VBtn: {
      rounded: 'lg',
    },
    VTextField: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
    },
    VSelect: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
    },
    VTextarea: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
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
