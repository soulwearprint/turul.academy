import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useLang } from '../contexts/LanguageContext'
import { api } from '../lib/api'
import TurulPortrait from '../components/TurulPortrait'
import { needsParentEmail, birthDateIsPlausible } from '../lib/age'

const MONTHS = {
  hu: ['január', 'február', 'március', 'április', 'május', 'június', 'július', 'augusztus', 'szeptember', 'október', 'november', 'december'],
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
}

// Asked once, for accounts that have no birth month and year yet. The server stores it (the database
// refuses these columns to the browser) and enforces the under-13 parent-email rule.
export default function AgePage() {
  const { session, setProfile } = useAuth()
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const now = new Date()
  const [month, setMonth] = useState('')
  const [year, setYear] = useState('')
  const [parentEmail, setParentEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const m = Number(month), y = Number(year)
  const complete = month !== '' && year !== '' && birthDateIsPlausible(now, y, m)
  const askParent = complete && needsParentEmail(now, y, m)
  const ready = complete && (!askParent || parentEmail.trim().includes('@'))

  async function submit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const body = { birth_year: y, birth_month: m }
      if (askParent) body.parent_email = parentEmail.trim()
      const updated = await api.account.birthDate(body, session?.access_token)
      setProfile(Array.isArray(updated) ? updated[0] : updated)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message || t('age.error'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center px-5 py-10">
      <TurulPortrait stage="explorer" size={96} />
      <form onSubmit={submit} className="card p-6 max-w-sm w-full mt-6 space-y-4">
        <h1 className="text-2xl font-extrabold text-slate-900 font-display">{t('age.title')}</h1>
        <p className="text-sm text-slate-600 leading-relaxed">{t('age.why')}</p>

        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm font-medium text-slate-700">
            {t('age.month')}
            <select required value={month} onChange={e => setMonth(e.target.value)} className="input mt-1.5">
              <option value="" />
              {MONTHS[lang === 'en' ? 'en' : 'hu'].map((name, i) => <option key={name} value={i + 1}>{name}</option>)}
            </select>
          </label>
          <label className="block text-sm font-medium text-slate-700">
            {t('age.year')}
            <input
              required
              inputMode="numeric"
              type="number"
              min={now.getFullYear() - 100}
              max={now.getFullYear()}
              value={year}
              onChange={e => setYear(e.target.value)}
              className="input mt-1.5"
            />
          </label>
        </div>

        {askParent && (
          <label className="block text-sm font-medium text-slate-700">
            {t('age.parent')}
            <input
              required
              type="email"
              value={parentEmail}
              onChange={e => setParentEmail(e.target.value)}
              className="input mt-1.5"
            />
            <span className="block text-xs text-slate-500 font-normal mt-1">{t('age.parent.why')}</span>
          </label>
        )}

        {error && (
          <div className="bg-red-50 text-red-600 text-sm rounded-xl px-4 py-3 border border-red-100">{error}</div>
        )}

        <button type="submit" disabled={!ready || loading} className="btn-primary w-full">{t('age.save')}</button>
        <p className="text-center text-sm">
          <Link to="/privacy" className="text-slate-500 underline underline-offset-2">{t('age.privacy')}</Link>
        </p>
      </form>
    </div>
  )
}
