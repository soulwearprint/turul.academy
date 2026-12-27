import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { translations } from './i18n.js'
import { CONSENT_TEXT_VERSION, CHILD_AGE_LIMIT, childLoginUrl, codeFromHash, statusOf, minutes } from './family.js'

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')

test('consent text version and age limit match the backend', () => {
  const py = read('../../../backend/core/family.py')
  assert.ok(py.includes(`CONSENT_TEXT_VERSION = "${CONSENT_TEXT_VERSION}"`))
  assert.match(py, new RegExp(`CHILD_AGE_LIMIT = ${CHILD_AGE_LIMIT}\\b`))
})

test('the QR link carries the code in the fragment (never sent to a server) and prefills the box', () => {
  const url = childLoginUrl('https://turul.academy', 'ABCDE-23456')
  assert.equal(url, 'https://turul.academy/c#ABCDE-23456')
  assert.equal(codeFromHash(new URL(url).hash), 'ABCDE-23456')
  assert.equal(codeFromHash(''), '')
})

test('the child page does not sign in by itself', () => {
  const page = read('../pages/ChildLoginPage.jsx')
  assert.doesNotMatch(page, /useEffect/)
  assert.match(page, /onSubmit={submit}/)
})

test('routes: /c and /child-login are public and not redirected away; /family needs a sign-in', () => {
  const app = read('../App.jsx')
  assert.match(app, /path="\/child-login" element={<ChildLoginPage \/>}/)
  assert.match(app, /path="\/c" element={<ChildLoginPage \/>}/)
  assert.match(app, /path="\/family" element={<RequireAuth><FamilyPage \/><\/RequireAuth>}/)
})

test('a child account sees no delete and no family link on the profile', () => {
  const page = read('../pages/ProfilePage.jsx')
  assert.match(page, /isChild \?[\s\S]*family\.child\.note[\s\S]*to="\/family"[\s\S]*to="\/profile\/delete"/)
})

test('api paths', () => {
  const api = read('./api.js')
  assert.match(api, /post\('\/api\/child\/login', { code }/)
  assert.match(api, /post\('\/api\/family\/children', body/)
  assert.match(api, /del\(`\/api\/family\/children\/\$\{id\}\?confirm=DELETE`/)
})

test('every child.* and family.* string exists in both languages', () => {
  const keys = Object.keys(translations).filter(k => /^(child|family)\./.test(k))
  assert.ok(keys.length >= 40)
  for (const k of keys) assert.ok(translations[k].hu && translations[k].en, k)
})

test('helpers', () => {
  assert.equal(statusOf(new Error('POST /api/child/login → 429: x')), 429)
  assert.equal(statusOf(new Error('network')), 0)
  assert.equal(minutes(90), 2)
})
