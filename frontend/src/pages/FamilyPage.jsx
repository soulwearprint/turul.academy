import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import { useAuth } from '../contexts/AuthContext'
import { useLang } from '../contexts/LanguageContext'
import { api } from '../lib/api'
import PageHeader from '../components/PageHeader'
import BottomNav from '../components/BottomNav'
import { CHILD_AGE_LIMIT, CONSENT_TEXT_VERSION, childLoginUrl, minutes, statusOf } from '../lib/family'
import { birthDateIsPlausible, ageOn } from '../lib/age'

const MONTHS = {
  hu: ['január', 'február', 'március', 'április', 'május', 'június', 'július', 'augusztus', 'szeptember', 'október', 'november', 'december'],
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
}

// Parent's page: children, a code (shown once) with QR, a summary of progress, pause/resume, copy, delete.
export default function FamilyPage() {
  const { session } = useAuth()
  const { t, lang } = useLang()
  const token = session?.access_token
  const [children, setChildren] = useState(null)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const [issued, setIssued] = useState(null)      // { name, code, qr } — shown once
  const [summary, setSummary] = useState(null)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const [typed, setTyped] = useState('')

  function load() {
    api.family.children(token).then(setChildren).catch(() => setError(t('family.error')))
  }
  useEffect(load, [token]) // eslint-disable-line react-hooks/exhaustive-deps

  async function show(name, code) {
    const qr = await QRCode.toDataURL(childLoginUrl(window.location.origin, code), { margin: 1, width: 220 })
    setIssued({ name, code, qr })
  }

  async function guarded(fn) {
    setError('')
    try { await fn() } catch (err) {
      const s = statusOf(err)
      setError(s === 403 ? t('family.error.confirm') : s === 409 ? t('family.error.version') : s === 422 ? t('family.error.invalid') : t('family.error'))
    }
  }

  async function addChild(form) {
    await guarded(async () => {
      const res = await api.family.addChild({ ...form, consent: true, consent_text_version: CONSENT_TEXT_VERSION }, token)
      setAdding(false)
      await show(res.child.display_name, res.code)
      load()
    })
  }

  async function newCode(c) {
    await guarded(async () => { const res = await api.family.resetCode(c.id, token); await show(c.display_name, res.code) })
  }

  async function toggleConsent(c) {
    await guarded(async () => {
      await api.family.setConsent(c.id, { granted: c.suspended, consent_text_version: CONSENT_TEXT_VERSION }, token)
      load()
    })
  }

  async function download(c) {
    await guarded(async () => {
      const url = URL.createObjectURL(await api.family.exportData(c.id, token))
      const a = document.createElement('a')
      a.href = url; a.download = 'turul-gyermek-adatai.json'
      document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url)
    })
  }

  async function remove(c) {
    await guarded(async () => {
      await api.family.remove(c.id, token)
      setConfirmDelete(null); setTyped(''); setSummary(null)
      load()
    })
  }

  return (
    <div className="min-h-screen pb-24">
      <PageHeader title={t('family.title')} backTo="/profile" />
      <div className="px-5 py-5 space-y-5 max-w-md mx-auto">
        {error && <div className="bg-red-50 text-red-600 text-sm rounded-xl px-4 py-3 border border-red-100">{error}</div>}

        {issued && (
          <section className="card p-5 space-y-3 text-center border border-amber-200 bg-amber-50">
            <h2 className="font-bold text-slate-900">{t('family.code.title', { name: issued.name })}</h2>
            <p className="text-3xl font-mono font-bold tracking-widest text-slate-900">{issued.code}</p>
            <img src={issued.qr} alt="QR" className="mx-auto" width="220" height="220" />
            <p className="text-sm text-slate-600">{t('family.code.once')}</p>
            <button className="btn-primary w-full" onClick={() => setIssued(null)}>{t('family.code.done')}</button>
          </section>
        )}

        {children === null && <p className="text-sm text-slate-500">…</p>}
        {children?.length === 0 && !adding && <p className="text-sm text-slate-600">{t('family.empty')}</p>}

        {children?.map(c => (
          <section key={c.id} className="card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-slate-900">{c.display_name}</h2>
              {c.suspended && <span className="chip bg-amber-100 text-amber-800">{t('family.paused')}</span>}
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm font-semibold">
              <button className="py-2 rounded-xl bg-slate-100" onClick={() => api.family.summary(c.id, token).then(setSummary).catch(() => setError(t('family.error')))}>{t('family.progress')}</button>
              <button className="py-2 rounded-xl bg-slate-100" onClick={() => newCode(c)}>{t('family.newcode')}</button>
              <button className="py-2 rounded-xl bg-slate-100" onClick={() => toggleConsent(c)}>{c.suspended ? t('family.resume') : t('family.pause')}</button>
              <button className="py-2 rounded-xl bg-slate-100" onClick={() => download(c)}>{t('family.copy')}</button>
            </div>
            {confirmDelete === c.id ? (
              <div className="space-y-2">
                <p className="text-sm text-slate-600 bg-red-50 border border-red-100 rounded-xl px-3 py-2.5">{t('family.delete.what')}</p>
                <input value={typed} onChange={e => setTyped(e.target.value)} className="input" placeholder={t('delete.account.word')} autoComplete="off" />
                <button
                  onClick={() => remove(c)}
                  disabled={typed.trim().toLocaleUpperCase() !== t('delete.account.word')}
                  className="w-full px-3 py-2.5 rounded-xl text-sm font-semibold text-white bg-red-500 disabled:opacity-40"
                >{t('delete.account.cta')}</button>
              </div>
            ) : (
              <button className="w-full text-sm font-semibold text-slate-500 py-2 hover:text-red-500" onClick={() => { setConfirmDelete(c.id); setTyped('') }}>{t('family.delete')}</button>
            )}
          </section>
        ))}

        {summary && (
          <section className="card p-5 space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-slate-900">{summary.child.display_name}</h2>
              <button className="text-sm text-slate-500" onClick={() => setSummary(null)}>✕</button>
            </div>
            <p className="text-xs text-slate-500">{t('family.summary.note')}</p>
            <dl className="text-sm text-slate-700 grid grid-cols-2 gap-x-3 gap-y-1">
              <dt>{t('family.summary.level')}</dt><dd className="font-semibold">{summary.level} · {summary.total_xp} XP</dd>
              <dt>{t('family.summary.streak')}</dt><dd className="font-semibold">{summary.streak_days}</dd>
              <dt>{t('family.summary.time')}</dt><dd className="font-semibold">{minutes(summary.total_seconds)} {t('family.summary.min')} ({minutes(summary.last7_seconds)} / 7 {t('family.summary.days')})</dd>
              <dt>{t('family.summary.lessons')}</dt><dd className="font-semibold">{summary.completed_lessons}</dd>
              <dt>{t('family.summary.quizzes')}</dt><dd className="font-semibold">{summary.quizzes_taken}{summary.quiz_average != null ? ` · ${summary.quiz_average}%` : ''}</dd>
            </dl>
            {summary.topics.length > 0 && (
              <ul className="text-sm text-slate-700 divide-y divide-slate-100">
                {summary.topics.map(tp => (
                  <li key={tp.topic_id} className="py-1.5 flex justify-between gap-3">
                    <span className="truncate">{tp.title}</span>
                    <span className="shrink-0 text-slate-500">{tp.lessons_completed}{tp.best_score != null ? ` · ${tp.best_score}%` : ''}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {adding ? <AddChildForm lang={lang} t={t} onSubmit={addChild} onCancel={() => setAdding(false)} />
          : <button className="btn-primary w-full" onClick={() => { setAdding(true); setIssued(null) }}>{t('family.add')}</button>}
      </div>
      <BottomNav />
    </div>
  )
}

function AddChildForm({ lang, t, onSubmit, onCancel }) {
  const now = new Date()
  const [f, setF] = useState({ nickname: '', grade: 6, month: '', year: '' })
  const [agreed, setAgreed] = useState(false)
  const [busy, setBusy] = useState(false)
  const m = Number(f.month), y = Number(f.year)
  const dateOk = f.month !== '' && f.year !== '' && birthDateIsPlausible(now, y, m)
  const young = dateOk && ageOn(now, y, m) < CHILD_AGE_LIMIT
  const ready = f.nickname.trim() && dateOk && young && agreed && !busy

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    await onSubmit({ nickname: f.nickname.trim(), grade: Number(f.grade), birth_year: y, birth_month: m })
    setBusy(false)
  }

  return (
    <form onSubmit={submit} className="card p-5 space-y-3">
      <h2 className="font-bold text-slate-900">{t('family.add')}</h2>
      <label className="block text-sm font-medium text-slate-700">{t('family.nickname')}
        <input required maxLength={30} value={f.nickname} onChange={e => setF({ ...f, nickname: e.target.value })} className="input mt-1.5" />
      </label>
      <label className="block text-sm font-medium text-slate-700">{t('profile.grade')}
        <select value={f.grade} onChange={e => setF({ ...f, grade: e.target.value })} className="input mt-1.5">
          {Array.from({ length: 8 }, (_, i) => i + 5).map(g => <option key={g} value={g}>{g}.</option>)}
        </select>
      </label>
      <div className="grid grid-cols-2 gap-3">
        <label className="block text-sm font-medium text-slate-700">{t('age.month')}
          <select required value={f.month} onChange={e => setF({ ...f, month: e.target.value })} className="input mt-1.5">
            <option value="" />
            {MONTHS[lang === 'en' ? 'en' : 'hu'].map((name, i) => <option key={name} value={i + 1}>{name}</option>)}
          </select>
        </label>
        <label className="block text-sm font-medium text-slate-700">{t('age.year')}
          <input required type="number" inputMode="numeric" min={now.getFullYear() - 20} max={now.getFullYear()} value={f.year} onChange={e => setF({ ...f, year: e.target.value })} className="input mt-1.5" />
        </label>
      </div>
      {dateOk && !young && <p className="text-xs text-red-500">{t('family.old', { n: CHILD_AGE_LIMIT })}</p>}
      <div className="text-xs text-slate-600 bg-slate-50 rounded-xl p-3 space-y-1.5">
        <p className="font-semibold">{t('family.consent.title')}</p>
        <p>{t('family.consent.1')}</p><p>{t('family.consent.2')}</p><p>{t('family.consent.3')}</p>
      </div>
      <label className="flex items-start gap-3 text-sm text-slate-700 leading-snug">
        <input type="checkbox" checked={agreed} onChange={e => setAgreed(e.target.checked)} className="mt-0.5 h-5 w-5 shrink-0 accent-turul-blue" />
        {t('family.consent.agree')}
      </label>
      <div className="flex gap-2">
        <button type="button" onClick={onCancel} className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-slate-600 bg-slate-100">{t('common.cancel')}</button>
        <button type="submit" disabled={!ready} className="flex-1 btn-primary">{t('family.create')}</button>
      </div>
    </form>
  )
}
