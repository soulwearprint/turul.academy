import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useLang } from '../contexts/LanguageContext'
import { api } from '../lib/api'
import PageHeader from '../components/PageHeader'
import BottomNav from '../components/BottomNav'

// Step 1: download a copy. Step 2: delete the account, after typing a confirmation word.
// Deleting is server-side (DELETE /api/account/me?confirm=DELETE); the typed word is only a speed bump.
export default function DeleteDataPage() {
  const { session, signOut } = useAuth()
  const { t } = useLang()
  const navigate = useNavigate()
  const [copy, setCopy] = useState(null)       // null | 'busy' | 'done' | 'error'
  const [typed, setTyped] = useState('')
  const [deleting, setDeleting] = useState(null) // null | 'busy' | 'error'
  const token = session?.access_token

  async function downloadCopy() {
    setCopy('busy')
    try {
      const blob = await api.account.exportData(token)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'turul-adataim.json'
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
      setCopy('done')
    } catch {
      setCopy('error')
    }
  }

  async function deleteAccount() {
    setDeleting('busy')
    try {
      await api.account.remove(token)
      await signOut()
      navigate('/login', { replace: true })
    } catch {
      setDeleting('error')
    }
  }

  const confirmed = typed.trim().toLocaleUpperCase() === t('delete.account.word')

  return (
    <div className="min-h-screen pb-24">
      <PageHeader title={t('delete.title')} backTo="/profile" />
      <div className="px-5 py-5 space-y-6 max-w-md mx-auto">
        <section className="card p-5 space-y-3">
          <h2 className="font-bold text-slate-900">{t('delete.copy.title')}</h2>
          <p className="text-sm text-slate-600">{t('delete.copy.why')}</p>
          <button onClick={downloadCopy} disabled={copy === 'busy'} className="btn-primary w-full">
            {copy === 'busy' ? '…' : copy === 'done' ? t('delete.copy.done') : t('delete.copy.cta')}
          </button>
          {copy === 'error' && <p className="text-xs text-red-500 text-center">{t('delete.copy.error')}</p>}
        </section>

        <section className="card p-5 space-y-3 border border-red-100">
          <h2 className="font-bold text-slate-900">{t('delete.account.title')}</h2>
          <p className="text-sm text-slate-600">{t('delete.account.what')}</p>
          <label className="block text-sm font-medium text-slate-700">
            {t('delete.account.type')}
            <input value={typed} onChange={e => setTyped(e.target.value)} className="input mt-1.5" autoComplete="off" />
          </label>
          <button
            onClick={deleteAccount}
            disabled={!confirmed || deleting === 'busy'}
            className="w-full px-3 py-2.5 rounded-xl text-sm font-semibold text-white bg-red-500 hover:bg-red-600 disabled:opacity-40"
          >
            {deleting === 'busy' ? '…' : t('delete.account.cta')}
          </button>
          {deleting === 'error' && <p className="text-xs text-red-500 text-center">{t('delete.account.error')}</p>}
        </section>
      </div>
      <BottomNav />
    </div>
  )
}
