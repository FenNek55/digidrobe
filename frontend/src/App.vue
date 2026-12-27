<template>
  <v-app>
    <!-- Native status-bar spacer ONLY when running as an installed standalone PWA with a top notch/island -->
    <v-system-bar
      v-if="pwaStore.isStandalone && pwaStore.safeAreaTop > 0"
      :height="pwaStore.safeAreaTop"
      color="surface"
      elevation="0"
      class="dd-pwa-statusbar pa-0"
    />

    <AppNavbar v-if="authStore.isAuthenticated" />

    <v-main>
      <router-view v-slot="{ Component, route }">
        <Transition name="dd-page" mode="out-in">
          <component :is="Component" :key="route.path" />
        </Transition>
      </router-view>
    </v-main>

    <template v-if="authStore.isAuthenticated">
      <AiStylistFab />
      <AiStylistDialog />
    </template>

    <v-snackbar
      v-model="uiStore.snackbar.show"
      :color="uiStore.snackbar.color"
      :timeout="uiStore.snackbar.timeout"
      location="bottom center"
      rounded="pill"
      elevation="4"
      class="dd-snackbar"
    >
      <div class="d-flex align-center ga-2">
        <v-icon :icon="uiStore.snackbar.icon" size="20" />
        <span>{{ uiStore.snackbar.message }}</span>
      </div>
      <template #actions>
        <v-btn
          variant="text"
          icon="mdi-close"
          size="small"
          aria-label="Close notification"
          @click="uiStore.hide()"
        />
      </template>
    </v-snackbar>
  </v-app>
</template>

<script setup>
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import { usePwaStore } from '@/stores/pwa'
import AppNavbar from '@/components/AppNavbar.vue'
import AiStylistFab from '@/components/AiStylistFab.vue'
import AiStylistDialog from '@/components/AiStylistDialog.vue'

const authStore = useAuthStore()
const uiStore = useUiStore()
const pwaStore = usePwaStore()
</script>
