import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useLang } from '../contexts/LanguageContext'
import { api } from '../lib/api'
import TurulPortrait from '../components/TurulPortrait'
import { codeFromHash, statusOf } from '../lib/family'

// A child signs in with the code their parent got (typed, or prefilled from the QR link /c#CODE).
// The QR link only fills the box: signing in is a deliberate tap, so opening it on a parent's device
// never switches accounts by itself.
export default function ChildLoginPage() {
  const { signInWithTokens } = useAuth()
  const { t } = useLang()
  const navigate = useNavigate()
  const { hash } = useLocation()
  const [code, setCode] = useState(codeFromHash(hash))
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const session = await api.child.login(code)
      await signInWithTokens(session)
      navigate('/', { replace: true })
    } catch (err) {
      const s = statusOf(err)
      setError(s === 429 ? t('child.error.many') : s === 403 ? t('child.error.paused') : s === 401 ? t('child.error.wrong') : t('child.error.other'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center px-5 py-10">
      <TurulPortrait stage="explorer" size={120} />
      <form onSubmit={submit} className="card p-6 max-w-sm w-full mt-6 space-y-4">
        <h1 className="text-2xl font-extrabold text-slate-900 font-display">{t('child.title')}</h1>
        <p className="text-sm text-slate-600 leading-relaxed">{t('child.why')}</p>
        <input
          autoFocus
          value={code}
          onChange={e => setCode(e.target.value.toUpperCase())}
          className="input text-center text-xl tracking-widest font-mono"
          placeholder="XXXXX-XXXXX"
          autoCapitalize="characters"
          autoComplete="off"
          spellCheck={false}
        />
        {error && <div className="bg-red-50 text-red-600 text-sm rounded-xl px-4 py-3 border border-red-100">{error}</div>}
        <button type="submit" disabled={loading || code.trim().length < 10} className="btn-primary w-full">
          {loading ? t('auth.loading') : t('child.submit')}
        </button>
        <p className="text-center text-sm">
          <Link to="/login" className="text-slate-500 underline underline-offset-2">{t('child.back')}</Link>
        </p>
      </form>
    </div>
  )
}
