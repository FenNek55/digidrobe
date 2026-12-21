export const CATEGORIES = [
  't-shirt',
  'shirt',
  'sweater',
  'hoodie',
  'jacket',
  'coat',
  'pants',
  'jeans',
  'shorts',
  'skirt',
  'dress',
  'shoes',
  'sneakers',
  'boots',
  'accessory',
  'jewelry',
  'hat',
  'bag',
  'other',
]

export const SEASONS = [
  'all-season',
  'spring',
  'summer',
  'autumn',
  'winter',
]

export const COLORS = [
  'black',
  'white',
  'gray',
  'navy',
  'blue',
  'red',
  'green',
  'olive',
  'beige',
  'brown',
  'yellow',
  'orange',
  'pink',
  'purple',
  'gold',
  'silver',
  'multicolor',
]

export const COLOR_HEX_MAP = {
  black: '#1E1E1E',
  white: '#F8F8F6',
  gray: '#8C9296',
  navy: '#20324E',
  blue: '#3B74B5',
  red: '#C03939',
  green: '#2E7D5B',
  olive: '#6B7441',
  beige: '#D9C8AE',
  brown: '#7A543B',
  yellow: '#E2BE42',
  orange: '#D97736',
  pink: '#D882A3',
  purple: '#7B5EA7',
  gold: 'linear-gradient(135deg, #F5D76E 0%, #D4AF37 50%, #9E7B1B 100%)',
  silver: 'linear-gradient(135deg, #F0F3F5 0%, #C0C6CC 50%, #8E959C 100%)',
  multicolor: 'conic-gradient(#E26D5C, #E2BE42, #2E7D5B, #3B74B5, #7B5EA7, #E26D5C)',
}

export const SORT_OPTIONS = [
  { value: 'newest', title: 'Newest first' },
  { value: 'oldest', title: 'Oldest first' },
  { value: 'name_asc', title: 'Name (A–Z)' },
  { value: 'name_desc', title: 'Name (Z–A)' },
]

export const AI_QUICK_PROMPTS = [
  'Casual weekend coffee run with comfortable layers',
  'Smart office look that feels polished yet relaxed',
  'Evening dinner outfit with a refined silhouette',
  'Sporty errand run for a breezy afternoon',
  'Rainy day layered outfit that stays sharp',
]

export const MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024

export const ACCEPTED_IMAGE_TYPES = [
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/heic',
  'image/heif',
]

export function formatLabel(value) {
  if (!value) return ''
  return String(value)
    .split('-')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('-')
}

export function getColorSwatchStyle(color) {
  const key = String(color || '').toLowerCase()
  const value = COLOR_HEX_MAP[key] || '#9AA0A6'
  return value.includes('gradient(')
    ? { backgroundImage: value }
    : { backgroundColor: value }
}

export function toSelectItems(values) {
  return values.map((value) => ({
    value,
    title: formatLabel(value),
  }))
}

export function validateImageFile(file) {
  if (!file) return 'Please select an image file.'
  if (file.type && !file.type.startsWith('image/')) {
    return 'Please choose a valid image file (JPEG, PNG, WebP, or HEIC).'
  }
  if (file.size > MAX_IMAGE_SIZE_BYTES) {
    return 'Image must be 10 MB or smaller.'
  }
  return null
}

export function formatRelativeDate(isoString) {
  if (!isoString) return ''
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return ''
  const diffMs = Date.now() - date.getTime()
  const diffMin = Math.floor(diffMs / 60000)
  if (diffMin < 1) return 'Just now'
  if (diffMin < 60) return `${diffMin}m ago`
  const diffHours = Math.floor(diffMin / 60)
  if (diffHours < 24) return `${diffHours}h ago`
  const diffDays = Math.floor(diffHours / 24)
  if (diffDays < 7) return `${diffDays}d ago`
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}
