<template>
  <v-app-bar
    elevation="0"
    height="70"
    class="dd-app-bar dd-glass border-b px-2 px-sm-4"
  >
    <div class="dd-page-container d-flex align-center w-100">
      <v-app-bar-nav-icon
        class="d-md-none mr-1"
        aria-label="Open navigation menu"
        @click="drawer = !drawer"
      />

      <router-link
        to="/"
        class="d-flex align-center ga-2 text-decoration-none mr-4"
      >
        <v-avatar size="38" rounded="xl" class="dd-gradient-bg elevation-2">
          <v-icon icon="mdi-hanger" color="white" size="21" />
        </v-avatar>
        <span class="text-h6 font-weight-bold text-high-emphasis tracking-tight">
          Digidrobe
        </span>
      </router-link>

      <nav class="d-none d-md-flex align-center ga-1 ml-3" aria-label="Main navigation">
        <v-btn
          v-for="link in navLinks"
          :key="link.to"
          :to="link.to"
          :prepend-icon="link.icon"
          :variant="route.path === link.to ? 'tonal' : 'text'"
          rounded="pill"
          :color="route.path === link.to ? 'primary' : undefined"
          class="dd-nav-pill px-4"
          :class="route.path === link.to ? 'font-weight-semibold' : ''"
          exact
        >
          {{ link.label }}
        </v-btn>
      </nav>

      <v-spacer />

      <div class="d-flex align-center ga-1 ga-sm-2">
        <v-tooltip :text="isDark ? 'Switch to light theme' : 'Switch to dark theme'" location="bottom">
          <template #activator="{ props: tooltipProps }">
            <v-btn
              v-bind="tooltipProps"
              icon
              variant="text"
              size="small"
              :aria-label="isDark ? 'Switch to light theme' : 'Switch to dark theme'"
              @click="toggleTheme"
            >
              <v-icon :icon="isDark ? 'mdi-weather-sunny' : 'mdi-weather-night'" />
            </v-btn>
          </template>
        </v-tooltip>

        <v-menu location="bottom end" :close-on-content-click="true">
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              variant="text"
              class="px-2"
              rounded="pill"
              aria-label="Account menu"
            >
              <v-avatar color="primary" size="32" class="mr-sm-2">
                <span class="text-caption font-weight-bold">
                  {{ authStore.initials }}
                </span>
              </v-avatar>
              <span class="d-none d-sm-inline text-body-2 font-weight-medium text-high-emphasis">
                {{ authStore.displayName }}
              </span>
              <v-icon icon="mdi-chevron-down" size="18" class="ml-1 d-none d-sm-inline" />
            </v-btn>
          </template>

          <v-card min-width="230" class="mt-2 dd-border-subtle" elevation="3">
            <v-list density="compact" class="py-2">
              <v-list-item class="mb-1">
                <v-list-item-title class="font-weight-semibold">
                  {{ authStore.displayName }}
                </v-list-item-title>
                <v-list-item-subtitle class="text-caption">
                  @{{ authStore.user?.username }}
                </v-list-item-subtitle>
              </v-list-item>
              <v-divider class="my-1" />
              <v-list-item
                prepend-icon="mdi-account-outline"
                title="Physique Photo"
                to="/physique"
              />
              <v-list-item
                prepend-icon="mdi-auto-fix"
                title="AI Outfits"
                to="/outfits"
              />
              <v-list-item
                v-if="pwaStore.showInstallOption"
                prepend-icon="mdi-cellphone-arrow-down"
                title="Install App"
                @click="pwaStore.triggerInstall()"
              />
              <v-divider class="my-1" />
              <v-list-item
                prepend-icon="mdi-logout"
                title="Sign out"
                base-color="error"
                @click="handleLogout"
              />
            </v-list>
          </v-card>
        </v-menu>
      </div>
    </div>
  </v-app-bar>

  <v-navigation-drawer
    v-model="drawer"
    temporary
    location="left"
    width="272"
    class="dd-mobile-drawer"
  >
    <div class="d-flex align-center ga-3 pa-4 border-b">
      <v-avatar size="38" rounded="xl" class="dd-gradient-bg">
        <v-icon icon="mdi-hanger" color="white" size="21" />
      </v-avatar>
      <div>
        <div class="text-subtitle-1 font-weight-bold">Digidrobe</div>
        <div class="text-caption text-medium-emphasis">Digital Wardrobe</div>
      </div>
    </div>

    <v-list nav density="comfortable" class="pa-3">
      <v-list-item
        v-for="link in navLinks"
        :key="link.to"
        :to="link.to"
        :prepend-icon="link.icon"
        :title="link.label"
        :active="route.path === link.to"
        color="primary"
        rounded="lg"
        exact
        @click="drawer = false"
      />
    </v-list>

    <template #append>
      <div class="pa-3 border-t">
        <v-btn
          block
          variant="tonal"
          color="primary"
          prepend-icon="mdi-auto-fix"
          class="mb-2"
          @click="openStylistFromDrawer"
        >
          Ask AI Stylist
        </v-btn>
        <v-btn
          v-if="pwaStore.showInstallOption"
          block
          variant="outlined"
          color="primary"
          prepend-icon="mdi-cellphone-arrow-down"
          class="mb-2"
          @click="installFromDrawer"
        >
          Install App
        </v-btn>
        <v-btn
          block
          variant="text"
          color="error"
          prepend-icon="mdi-logout"
          @click="handleLogout"
        >
          Sign out
        </v-btn>
      </div>
    </template>
  </v-navigation-drawer>

  <v-dialog v-model="pwaStore.iosGuideOpen" max-width="400">
    <v-card color="surface" class="dd-card pa-5">
      <div class="d-flex align-center ga-3 mb-3">
        <v-avatar size="40" rounded="xl" class="dd-gradient-bg">
          <v-icon icon="mdi-cellphone-arrow-down" color="white" size="21" />
        </v-avatar>
        <div class="text-h6 font-weight-semibold leading-tight">
          Install Digidrobe
        </div>
      </div>
      <p class="text-body-2 text-medium-emphasis mb-3">
        Add Digidrobe to your iPhone or iPad Home Screen for a fullscreen, native app experience:
      </p>
      <ol class="text-body-2 pl-5 mb-4 d-flex flex-column ga-2">
        <li>Tap the <strong>Share</strong> icon in Safari's toolbar.</li>
        <li>Scroll down and tap <strong>Add to Home Screen</strong>.</li>
        <li>Tap <strong>Add</strong> in the top-right corner.</li>
      </ol>
      <div class="d-flex justify-end">
        <v-btn color="primary" variant="flat" rounded="pill" @click="pwaStore.iosGuideOpen = false">
          Got it
        </v-btn>
      </div>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useTheme } from 'vuetify'
import { useAuthStore } from '@/stores/auth'
import { useWardrobeStore } from '@/stores/wardrobe'
import { useAiStore } from '@/stores/ai'
import { useUiStore } from '@/stores/ui'
import { syncThemeColorMeta, usePwaStore } from '@/stores/pwa'

const THEME_STORAGE_KEY = 'digidrobe_theme'

const route = useRoute()
const router = useRouter()
const theme = useTheme()
const authStore = useAuthStore()
const wardrobeStore = useWardrobeStore()
const aiStore = useAiStore()
const uiStore = useUiStore()
const pwaStore = usePwaStore()

const drawer = ref(false)

const navLinks = [
  { to: '/', label: 'Wardrobe', icon: 'mdi-wardrobe-outline' },
  { to: '/physique', label: 'Physique', icon: 'mdi-human-male-height' },
  { to: '/outfits', label: 'AI Outfits', icon: 'mdi-creation-outline' },
]

const isDark = computed(() => theme.global.current.value.dark)

function toggleTheme() {
  const next = isDark.value ? 'light' : 'dark'
  theme.global.name.value = next
  syncThemeColorMeta(next === 'dark')
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, next)
  } catch {
    // Ignore storage access errors
  }
}

function installFromDrawer() {
  drawer.value = false
  pwaStore.triggerInstall()
}

function openStylistFromDrawer() {
  drawer.value = false
  aiStore.openDialog()
}

async function handleLogout() {
  drawer.value = false
  try {
    await authStore.logout()
  } catch {
    authStore.clearSession()
  }
  wardrobeStore.clearState()
  aiStore.clearState()
  uiStore.showInfo('Signed out.')
  router.push({ name: 'login' })
}
</script>
