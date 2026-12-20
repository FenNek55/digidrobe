import axios from 'axios'

const STATE_CHANGING_METHODS = new Set(['post', 'put', 'patch', 'delete'])
const AUTH_EXEMPT_PATHS = new Set(['/auth/me', '/auth/login', '/auth/register'])

let csrfTokenGetter = () => ''
let unauthorizedHandler = () => {}

export function configureApiClient({ getCsrfToken, onUnauthorized }) {
  if (typeof getCsrfToken === 'function') {
    csrfTokenGetter = getCsrfToken
  }
  if (typeof onUnauthorized === 'function') {
    unauthorizedHandler = onUnauthorized
  }
}

const apiClient = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 120000,
})

function normalizePath(url) {
  if (!url) return ''
  const path = url.split('?')[0]
  return path.startsWith('/') ? path : `/${path}`
}

apiClient.interceptors.request.use((config) => {
  const method = String(config.method || 'get').toLowerCase()
  if (STATE_CHANGING_METHODS.has(method)) {
    const token = csrfTokenGetter()
    if (token) {
      config.headers = config.headers || {}
      config.headers['X-CSRF-Token'] = token
    }
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const path = normalizePath(error?.config?.url)
    if (status === 401 && !AUTH_EXEMPT_PATHS.has(path)) {
      unauthorizedHandler()
    }
    return Promise.reject(error)
  },
)

export function extractErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  if (!err) return fallback
  const data = err.response?.data
  if (typeof data?.detail === 'string' && data.detail.trim()) {
    return data.detail
  }
  if (Array.isArray(data?.detail) && data.detail.length > 0) {
    const first = data.detail[0]
    if (typeof first?.msg === 'string') {
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : null
      return field && field !== 'body' ? `${field}: ${first.msg}` : first.msg
    }
  }
  if (typeof data?.message === 'string' && data.message.trim()) {
    return data.message
  }
  if (err.code === 'ECONNABORTED') {
    return 'The request timed out. Please try again.'
  }
  if (err.message === 'Network Error') {
    return 'Unable to reach the Digidrobe server on your network.'
  }
  return fallback
}

export default apiClient
