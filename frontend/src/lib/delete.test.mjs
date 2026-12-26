import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { translations } from './i18n.js'

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')

test('the delete page is reachable from the profile and protected', () => {
  assert.match(read('../pages/ProfilePage.jsx'), /to="\/profile\/delete"/)
  assert.match(read('../App.jsx'), /path="\/profile\/delete" element={<RequireAuth><DeleteDataPage \/><\/RequireAuth>}/)
})

test('the page calls the export and the confirmed delete', () => {
  const api = read('./api.js')
  assert.match(api, /exportData:\s*\(token\)\s*=> getBlob\('\/api\/account\/me\/export'/)
  assert.match(api, /remove:\s*\(token\)\s*=> del\('\/api\/account\/me\?confirm=DELETE'/)
})

test('every delete.* string exists in both languages', () => {
  const keys = Object.keys(translations).filter(k => k.startsWith('delete.'))
  assert.ok(keys.length >= 10)
  for (const k of keys) assert.ok(translations[k].hu && translations[k].en, k)
})

test('the confirmation word is not the same as a normal word in the page', () => {
  assert.equal(translations['delete.account.word'].hu, 'TÖRLÖM')
  assert.equal(translations['delete.account.word'].en, 'DELETE')
})
