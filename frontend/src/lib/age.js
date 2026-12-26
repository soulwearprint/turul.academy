// Mirror of backend/core/age.py: age from birth month and year, counted from the 1st of the birth month.
export const UNDER_13 = 13

export function ageOn(today, birthYear, birthMonth) {
  let years = today.getFullYear() - birthYear
  if (today.getMonth() + 1 < birthMonth) years -= 1
  return years
}

export function needsParentEmail(today, birthYear, birthMonth) {
  return ageOn(today, birthYear, birthMonth) < UNDER_13
}

export function birthDateIsPlausible(today, birthYear, birthMonth) {
  if (!(birthMonth >= 1 && birthMonth <= 12) || !Number.isInteger(birthYear)) return false
  if (birthYear * 12 + birthMonth > today.getFullYear() * 12 + today.getMonth() + 1) return false
  const age = ageOn(today, birthYear, birthMonth)
  return age >= 4 && age <= 100
}
