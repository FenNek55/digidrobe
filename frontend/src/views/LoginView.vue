<template>
  <v-container class="fill-height d-flex align-center justify-center py-8 px-4" fluid>
    <div style="width: 100%; max-width: 440px;">
      <div class="text-center mb-6 dd-fade-up">
        <v-avatar size="62" rounded="xl" class="dd-gradient-bg mb-3 elevation-3">
          <v-icon icon="mdi-hanger" color="white" size="34" />
        </v-avatar>
        <h1 class="text-h4 font-weight-bold text-high-emphasis tracking-tight">Digidrobe</h1>
        <p class="text-body-2 text-medium-emphasis mt-1">
          Your private digital wardrobe &amp; AI outfit stylist
        </p>
      </div>

      <v-card color="surface" class="dd-card dd-glass dd-border-subtle dd-fade-up pa-2">
        <v-tabs
          v-model="activeTab"
          color="primary"
          grow
          class="border-b mb-2"
          @update:model-value="errorMessage = ''"
        >
          <v-tab value="login">Sign In</v-tab>
          <v-tab value="register">Create Account</v-tab>
        </v-tabs>

        <v-card-text class="pa-4 pa-sm-5">
          <v-alert
            v-if="errorMessage"
            type="error"
            variant="tonal"
            density="compact"
            class="mb-4"
            closable
            @click:close="errorMessage = ''"
          >
            {{ errorMessage }}
          </v-alert>

          <v-window v-model="activeTab">
            <!-- Sign In Form -->
            <v-window-item value="login">
              <v-form ref="loginFormRef" @submit.prevent="handleLogin">
                <v-text-field
                  v-model="loginForm.identifier"
                  label="Username or email"
                  prepend-inner-icon="mdi-account-outline"
                  autocomplete="username"
                  :rules="[rules.required]"
                  class="mb-2"
                />

                <v-text-field
                  v-model="loginForm.password"
                  label="Password"
                  prepend-inner-icon="mdi-lock-outline"
                  :type="showPassword ? 'text' : 'password'"
                  :append-inner-icon="showPassword ? 'mdi-eye-off-outline' : 'mdi-eye-outline'"
                  autocomplete="current-password"
                  :rules="[rules.required]"
                  class="mb-4"
                  @click:append-inner="showPassword = !showPassword"
                />

                <v-btn
                  type="submit"
                  size="large"
                  block
                  variant="flat"
                  rounded="pill"
                  class="dd-gradient-btn"
                  :loading="authStore.loading"
                >
                  Sign In
                </v-btn>
              </v-form>
            </v-window-item>

            <!-- Register Form -->
            <v-window-item value="register">
              <v-form ref="registerFormRef" @submit.prevent="handleRegister">
                <v-text-field
                  v-model="registerForm.username"
                  label="Username *"
                  prepend-inner-icon="mdi-at"
                  autocomplete="username"
                  :rules="[rules.required, rules.username]"
                  class="mb-2"
                />

                <v-text-field
                  v-model="registerForm.display_name"
                  label="Display name (optional)"
                  prepend-inner-icon="mdi-badge-account-outline"
                  autocomplete="name"
                  class="mb-2"
                />

                <v-text-field
                  v-model="registerForm.email"
                  label="Email *"
                  type="email"
                  prepend-inner-icon="mdi-email-outline"
                  autocomplete="email"
                  :rules="[rules.required, rules.email]"
                  class="mb-2"
                />

                <v-text-field
                  v-model="registerForm.password"
                  label="Password *"
                  prepend-inner-icon="mdi-lock-outline"
                  :type="showPassword ? 'text' : 'password'"
                  :append-inner-icon="showPassword ? 'mdi-eye-off-outline' : 'mdi-eye-outline'"
                  autocomplete="new-password"
                  hint="At least 8 characters"
                  :rules="[rules.required, rules.minPassword]"
                  class="mb-2"
                  @click:append-inner="showPassword = !showPassword"
                />

                <v-text-field
                  v-model="registerForm.invite_code"
                  label="Invite code (if required)"
                  prepend-inner-icon="mdi-ticket-outline"
                  autocomplete="off"
                  class="mb-4"
                />

                <v-btn
                  type="submit"
                  size="large"
                  block
                  variant="flat"
                  rounded="pill"
                  class="dd-gradient-btn"
                  :loading="authStore.loading"
                >
                  Create Account
                </v-btn>
              </v-form>
            </v-window-item>
          </v-window>
        </v-card-text>
      </v-card>

      <div class="d-flex align-center justify-center ga-2 text-caption text-medium-emphasis mt-5 text-center">
        <v-icon icon="mdi-shield-home-outline" size="16" color="primary" />
        <span>
          Hosted privately on your local network. Photos and accounts stay on your device.
        </span>
      </div>
    </div>
  </v-container>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import { extractErrorMessage } from '@/api/client'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUiStore()

const activeTab = ref('login')
const showPassword = ref(false)
const errorMessage = ref('')
const loginFormRef = ref(null)
const registerFormRef = ref(null)

const loginForm = reactive({
  identifier: '',
  password: '',
})

const registerForm = reactive({
  username: '',
  display_name: '',
  email: '',
  password: '',
  invite_code: '',
})

const rules = {
  required: (v) => Boolean(v && String(v).trim()) || 'This field is required',
  email: (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(v || '').trim()) || 'Enter a valid email address',
  username: (v) =>
    /^[a-zA-Z0-9._-]{3,32}$/.test(String(v || '').trim()) ||
    'Use 3–32 characters (letters, numbers, ., _, -)',
  minPassword: (v) => String(v || '').length >= 8 || 'Password must be at least 8 characters',
}

function getSafeRedirectTarget() {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    return redirect
  }
  return '/'
}

async function handleLogin() {
  errorMessage.value = ''
  const { valid } = await loginFormRef.value.validate()
  if (!valid) return

  try {
    await authStore.login(loginForm)
    uiStore.showSuccess(`Welcome back, ${authStore.displayName}!`)
    router.push(getSafeRedirectTarget())
  } catch (err) {
    errorMessage.value = extractErrorMessage(err, 'Invalid username/email or password.')
  }
}

async function handleRegister() {
  errorMessage.value = ''
  const { valid } = await registerFormRef.value.validate()
  if (!valid) return

  try {
    await authStore.register(registerForm)
    uiStore.showSuccess('Account created! Welcome to Digidrobe.')
    router.push('/')
  } catch (err) {
    errorMessage.value = extractErrorMessage(err, 'Could not create your account.')
  }
}
</script>
