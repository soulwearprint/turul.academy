import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { ageOn, needsParentEmail, birthDateIsPlausible } from './age.js'

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
const today = new Date(2026, 11, 26) // 26 Dec 2026

test('age is counted from the 1st of the birth month, like the backend', () => {
  assert.equal(ageOn(today, 2010, 12), 16)
  assert.equal(ageOn(new Date(2026, 5, 1), 2013, 12), 12)
  assert.equal(ageOn(new Date(2026, 1, 28), 2010, 3), 15)
})

test('under 13 needs a parent email; turning 13 this month does not', () => {
  assert.equal(needsParentEmail(today, 2016, 5), true)
  assert.equal(needsParentEmail(today, 2013, 12), false)
  assert.equal(needsParentEmail(new Date(2026, 10, 30), 2013, 12), true)
})

test('implausible dates are refused', () => {
  assert.equal(birthDateIsPlausible(today, 2027, 1), false)
  assert.equal(birthDateIsPlausible(today, 1900, 1), false)
  assert.equal(birthDateIsPlausible(today, 2011, 13), false)
  assert.equal(birthDateIsPlausible(today, 2011, 5), true)
})

test('profile without a birth date is sent to the age page, and the page is protected', () => {
  assert.match(read('../pages/HomePage.jsx'), /birth_month[\s\S]*navigate\('\/age'\)/)
  assert.match(read('../App.jsx'), /path="\/age" element={<RequireAuth><AgePage \/><\/RequireAuth>}/)
  assert.match(read('./api.js'), /birthDate:\s*\(body, token\)\s*=> post\('\/api\/account\/me\/birth-date'/)
})
