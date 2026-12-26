import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { privacy, BACKUP_DAYS, CONTACT_EMAIL, MINIMUM_AGE_ALONE } from '../content/privacy.js'

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
const text = page => page.sections.flatMap(s => [s.title, ...s.body.flat(2)]).join(' ')

test('both languages have the same sections, paragraphs and list items', () => {
  const shape = page => page.sections.map(s => [s.id, s.body.map(b => (typeof b === 'string' ? 'p' : b.length))])
  assert.deepEqual(shape(privacy.hu), shape(privacy.en))
})

test('both languages state the same numbers, contact and providers', () => {
  for (const page of [privacy.hu, privacy.en]) {
    for (const fact of [CONTACT_EMAIL, `${BACKUP_DAYS} `, `${MINIMUM_AGE_ALONE}`, 'Supabase', 'Railway', 'Vercel', 'Resend',
      'Google Fonts', 'Google Drive', 'GitHub', 'NAIH']) assert.ok(text(page).includes(fact), fact)
  }
})

test('the page is public and linked from sign-in and the profile', () => {
  assert.match(read('../App.jsx'), /path="\/privacy" element={<PrivacyPage \/>}/)
  for (const page of ['LoginPage', 'ProfilePage']) assert.match(read(`../pages/${page}.jsx`), /to="\/privacy"/)
})

test('signing up needs the age statement, with the age the policy names', () => {
  assert.match(read('../pages/LoginPage.jsx'), /type="checkbox"\s+required/)
  assert.equal((read('./i18n.js').match(new RegExp(`'auth.age':[^}]*${MINIMUM_AGE_ALONE}[^}]*${MINIMUM_AGE_ALONE}`)) || []).length, 1)
})

test('what the policy denies is not in the code', () => {
  assert.doesNotMatch(read('../pages/OnboardingPage.jsx'), /birth_year|school/)
  assert.doesNotMatch(read('../../package.json'), /analytics|sentry|posthog/i)
})
