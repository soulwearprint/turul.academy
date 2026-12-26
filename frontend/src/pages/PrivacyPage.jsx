import { Link } from 'react-router-dom'
import { useLang } from '../contexts/LanguageContext'
import { privacy } from '../content/privacy'

function Block({ block }) {
  if (typeof block === 'string') return <p>{block}</p>
  return (
    <ul className="list-disc pl-5 space-y-1.5">
      {block.map((item, i) => (
        <li key={i}>{typeof item === 'string' ? item : <><strong className="text-slate-900">{item[0]}</strong> {item[1]}</>}</li>
      ))}
    </ul>
  )
}

/** Public: readable before signing up, and from the profile. */
export default function PrivacyPage() {
  const { t, lang, setLang } = useLang()
  const page = privacy[lang] ?? privacy.hu

  return (
    <main lang={lang} className="min-h-screen bg-slate-50 px-5 py-8">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center justify-between gap-4 mb-6 text-sm font-semibold text-turul-blue">
          <Link to="/" className="py-2">{t('privacy.back')}</Link>
          <button onClick={() => setLang(lang === 'hu' ? 'en' : 'hu')} className="py-2">
            {lang === 'hu' ? 'English' : 'Magyar'}
          </button>
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 font-display">{page.title}</h1>
        <p className="mt-2 text-sm text-slate-500">{page.updated}</p>
        {page.sections.map(s => (
          <section key={s.id} id={s.id} className="mt-8 space-y-3 text-[15px] leading-relaxed text-slate-700">
            <h2 className="text-lg font-bold text-slate-900 font-display">{s.title}</h2>
            {s.body.map((block, i) => <Block key={i} block={block} />)}
          </section>
        ))}
      </div>
    </main>
  )
}
