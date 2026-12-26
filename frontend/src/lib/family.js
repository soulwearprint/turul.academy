// Must equal CONSENT_TEXT_VERSION in backend/core/family.py (family.test.mjs checks). Change both whenever the
// consent text below (i18n 'family.consent.*') changes: the version is stored with every consent.
export const CONSENT_TEXT_VERSION = '2026-12-draft-1'
export const CHILD_AGE_LIMIT = 16

export function childLoginUrl(origin, code) {
  return `${origin}/c#${code}`
}

export function codeFromHash(hash) {
  return (hash || '').replace(/^#/, '').trim()
}

export function minutes(seconds) {
  return Math.round((seconds || 0) / 60)
}

// api.js errors read "POST /path → 429: body"; the page only needs the number.
export function statusOf(err) {
  const m = /→ (\d{3})/.exec(err?.message || '')
  return m ? Number(m[1]) : 0
}
