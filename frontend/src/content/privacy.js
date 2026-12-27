/**
 * The privacy policy, Hungarian and English, section for section (src/lib/privacy.test.mjs checks that they match).
 *
 * It states what the code does. If one of these changes, change the text in both languages:
 *  - what is stored (user_profiles, *_progress, quiz results, content_reports) and what outlives an account
 *  - who receives data: a new service, analytics, or an AI feature that sees what a student does
 *  - BACKUP_DAYS / INTRADAY_BACKUP_DAYS: `retention_days` / `intraday_days` in soulwearprint/supabase-drive-backup
 *
 * A section's `body` holds paragraphs (strings) and lists (arrays). A list item is a string or [bold lead, rest].
 */
export const PRIVACY_UPDATED = '2026-12-26'
export const CONTACT_EMAIL = 'support@turul.academy'
export const MINIMUM_AGE_ALONE = 16
export const BACKUP_DAYS = 35
export const INTRADAY_BACKUP_DAYS = 3

const OPERATOR = 'Häckl Gábor e.v.'

export const privacy = {
  hu: {
    title: 'Adatkezelési tájékoztató',
    updated: 'Utolsó módosítás: 2026. december 26.',
    sections: [
      { id: 'who', title: 'Ki kezeli az adataidat?', body: [
        `A Turul Academyt a ${OPERATOR} működteti (2141 Csömör, Liget utca 33.). Ő az adatkezelő. Ha kérdésed van az adataidról, írj ide: ${CONTACT_EMAIL}.`,
      ] },
      { id: 'what', title: 'Milyen adatokat tárolunk?', body: [
        [
          ['Fiók:', 'az e-mail-címed és a jelszavad. A jelszót csak visszafejthetetlen formában tároljuk, mi sem látjuk.'],
          ['Profil:', 'a beceneved, az évfolyamod, a kedvenc tanulási módod és a nyelv. Becenévnek nem kell a valódi nevedet megadnod.'],
          ['Tanulás:', 'a tantárgyaid, a megnyitott és befejezett leckék, a tanulással töltött idő, a kvízválaszaid és eredményeid, a pontjaid, a sorozatod és a kitűzőid.'],
          ['Hibajelzések:', 'ha hibát jelzel egy kártyán, az oka, a megjegyzésed és az időpont. Aki a jelzéseket átnézi, nem látja, ki küldte. Kérjük, ne írj bele személyes adatot.'],
          ['Technikai adatok:', 'a kiszolgálóink naplózzák a kéréseket, például az IP-címet és az időpontot, hogy a szolgáltatás működjön és biztonságos legyen.'],
        ],
        'Nem kérjük a születési dátumodat, az iskoládat, a tartózkodási helyedet vagy a névjegyeidet, és nem használjuk a kamerádat vagy a mikrofonodat. Nincs reklám, és nem használunk látogatottságmérő vagy követő programot.',
      ] },
      { id: 'device', title: 'Mi marad az eszközödön?', body: [
        'A böngésződ megőrzi a bejelentkezésedet, a nyelvet és néhány beállítást (például a felolvasás sebességét és a Turulod kinézetét). A megnyitott leckéket is elmenti, hogy internet nélkül is olvashasd őket, és ha nincs kapcsolat, legfeljebb 24 óráig a még el nem küldött haladásodat. Ezek a működéshez kellenek. A böngésződ beállításaiban bármikor törölheted őket.',
      ] },
      { id: 'why', title: 'Mire és milyen alapon használjuk?', body: [
        [
          ['Hogy működjön a fiókod és a tanulás', '(bejelentkezés, haladás, kvízek, kitűzők): ez a veled kötött megállapodás teljesítéséhez kell.'],
          ['Hogy kijavítsuk a hibákat, és biztonságos legyen a szolgáltatás:', 'ez a jogos érdekünk.'],
        ],
        'Az adataidat nem adjuk el, nem használjuk reklámra, és nem hozunk rólad olyan automatikus döntést, amelynek jogi vagy hasonlóan jelentős hatása lenne.',
      ] },
      { id: 'ai', title: 'Mesterséges intelligencia', body: [
        'A tananyag egy része mesterséges intelligencia segítségével készült, előre. Amit te csinálsz az alkalmazásban, a kvízválaszaidat is beleértve, nem küldjük el egyetlen MI-szolgáltatónak sem.',
        'A felolvasás előre elkészített hangfájlokból szól. Ahol még nincs ilyen, ott a böngésződ saját hangja olvassa fel a lecke szövegét.',
      ] },
      { id: 'providers', title: 'Kik segítenek a működtetésben?', body: [
        'Csak ezek a szolgáltatók kapnak adatot, és csak a feladatukhoz:',
        [
          ['Supabase', '– adatbázis, bejelentkezés és fájltárolás, az EU-ban (Írországban).'],
          ['Railway és Vercel', '– ezeken fut az alkalmazás kiszolgálója és a weboldal.'],
          ['Resend', '– a fiókodhoz tartozó e-mailek kézbesítése, például a regisztráció megerősítése.'],
          ['Google Fonts', '– a betűtípusok innen töltődnek be, ezért a Google látja az IP-címedet.'],
          ['Google Drive', '– az adatbázis és a feltöltött fájlok biztonsági mentéseit tárolja. A mentések már titkosítva kerülnek oda, és a kulcs csak nálunk van.'],
          ['GitHub', '– ezen fut a mentéseket készítő és titkosító feladat. Másolatot nem őriz meg róluk.'],
        ],
      ] },
      { id: 'transfers', title: 'Adatok az EU-n kívül', body: [
        'Egyes szolgáltatók az Európai Gazdasági Térségen kívül is kezelhetnek adatot. Ilyenkor megfelelő garanciák, például az EU általános szerződési feltételei védik az adataidat.',
      ] },
      { id: 'retention', title: 'Meddig őrizzük meg?', body: [
        'Az adataidat addig tároljuk, amíg van fiókod.',
        `Hogy hiba után helyre tudjuk állítani a szolgáltatást, titkosított biztonsági mentéseket készítünk: az éjszakaiakat ${BACKUP_DAYS} napig, a napközbenieket ${INTRADAY_BACKUP_DAYS} napig őrizzük. Amit törölsz, az a mentésekből legfeljebb ennyi idő után tűnik el.`,
      ] },
      { id: 'delete', title: 'Hogyan törölheted az adataidat?', body: [
        [
          ['A haladásodat', 'magad is törölheted: Profil → Összes haladás törlése. A fiókod, a profilod és a tantárgyaid megmaradnak.'],
          ['A fiókodat', `magad is törölheted: Profil → Adataim törlése, ahol előtte másolatot is letölthetsz az adataidról. Ezzel törlődik a fiókod, a profilod és minden tanulási adatod. Ha nem sikerül, írj a ${CONTACT_EMAIL} címre arról az e-mail-címről, amellyel regisztráltál.`],
        ],
        'Az elküldött hibajelzések megmaradnak, de a fiók törlésekor a hozzájuk írt megjegyzést is töröljük, és már nem kapcsolódnak hozzád.',
      ] },
      { id: 'rights', title: 'Milyen jogaid vannak?', body: [
        `Kérheted, hogy megmutassuk, kijavítsuk vagy töröljük az adataidat, hogy másolatot adjunk róluk, vagy hogy korlátozzuk a kezelésüket, és tiltakozhatsz is ellene. Ehhez írj a ${CONTACT_EMAIL} címre.`,
        'Ha úgy érzed, hogy nem bánunk jól az adataiddal, panaszt tehetsz a Nemzeti Adatvédelmi és Információszabadság Hatóságnál (NAIH, naih.hu).',
      ] },
      { id: 'age', title: `Ha még nem vagy ${MINIMUM_AGE_ALONE} éves`, body: [
        `${MINIMUM_AGE_ALONE} éves kor alatt a szülődnek vagy a gondviselődnek kell létrehoznia a fiókodat: a saját fiókjából (Profil → Gyerekek) külön fiókot nyit neked, e-mail-cím nélkül, kóddal vagy QR-kóddal lépsz be. Ő adja a hozzájárulást az adataid kezeléséhez, látja a haladásod összesítőjét (tanulási idő, elvégzett leckék, kvízátlag, a válaszaidat nem), visszavonhatja a hozzájárulását (ilyenkor a fiókod szünetel), másolatot kérhet az adataidról, és törölheti a fiókodat. Segítségért írj a ${CONTACT_EMAIL} címre.`,
        'Ha kiderül, hogy valaki ilyen hozzájárulás nélkül regisztrált, töröljük a fiókját.',
      ] },
      { id: 'changes', title: 'Ha ez a tájékoztató változik', body: [
        'A változásokat itt tesszük közzé, az új dátummal. Ha a változás fontos számodra, e-mailben is szólunk.',
      ] },
    ],
  },
  en: {
    title: 'Privacy Policy',
    updated: 'Last updated: 26 December 2026',
    sections: [
      { id: 'who', title: 'Who looks after your data?', body: [
        `Turul Academy is run by ${OPERATOR} (2141 Csömör, Liget utca 33, Hungary), who is the data controller. If you have a question about your data, write to ${CONTACT_EMAIL}.`,
      ] },
      { id: 'what', title: 'What do we store?', body: [
        [
          ['Account:', 'your email address and password. The password is stored only in a form that cannot be turned back, so we cannot see it either.'],
          ['Profile:', 'your nickname, your grade, your preferred way of learning and the language. The nickname does not have to be your real name.'],
          ['Learning:', 'your subjects, the lessons you open and finish, the time you spend learning, your quiz answers and results, your points, your streak and your badges.'],
          ['Error reports:', 'if you report a mistake on a card, the reason, your comment and the time. The person who reviews reports does not see who sent them. Please do not put personal details in them.'],
          ['Technical data:', 'our servers log requests, such as the IP address and the time, to keep the service working and secure.'],
        ],
        'We do not ask for your date of birth, your school, your location or your contacts, and we do not use your camera or microphone. There are no ads, and we use no visitor statistics or tracking software.',
      ] },
      { id: 'device', title: 'What stays on your device?', body: [
        'Your browser keeps your sign-in, the language and a few settings (such as the read-aloud speed and how your Turul looks). It also saves the lessons you open so you can read them offline and, when there is no connection, your unsent progress for up to 24 hours. The app needs these to work. You can delete them in your browser settings at any time.',
      ] },
      { id: 'why', title: 'What do we use it for, and on what basis?', body: [
        [
          ['To run your account and your learning', '(sign-in, progress, quizzes, badges): we need this to carry out our agreement with you.'],
          ['To fix mistakes and keep the service secure:', 'this is our legitimate interest.'],
        ],
        'We do not sell your data, we do not use it for advertising, and we make no automated decisions about you that would have a legal or similarly significant effect.',
      ] },
      { id: 'ai', title: 'Artificial intelligence', body: [
        'Some of the learning material was made in advance with the help of artificial intelligence. What you do in the app, including your quiz answers, is not sent to any AI provider.',
        'Read-aloud plays audio files made in advance. Where there is none yet, your browser’s own voice reads the text of the lesson.',
      ] },
      { id: 'providers', title: 'Who helps us run it?', body: [
        'Only these providers receive data, and only for their task:',
        [
          ['Supabase', '– database, sign-in and file storage, in the EU (Ireland).'],
          ['Railway and Vercel', '– run the app’s server and the website.'],
          ['Resend', '– delivers emails about your account, such as the sign-up confirmation.'],
          ['Google Fonts', '– the typefaces load from here, so Google sees your IP address.'],
          ['Google Drive', '– stores our backups of the database and of uploaded files. They are encrypted before they get there, and only we hold the key.'],
          ['GitHub', '– runs the job that makes and encrypts those backups. It keeps no copy of them.'],
        ],
      ] },
      { id: 'transfers', title: 'Data outside the EU', body: [
        'Some providers may also process data outside the European Economic Area. Where that happens, suitable safeguards such as the EU Standard Contractual Clauses protect your data.',
      ] },
      { id: 'retention', title: 'How long do we keep it?', body: [
        'We keep your data for as long as you have an account.',
        `So that we can restore the service after a fault, we make encrypted backups: nightly ones are kept for ${BACKUP_DAYS} days, those made during the day for ${INTRADAY_BACKUP_DAYS} days. What you delete is gone from the backups after that time at the latest.`,
      ] },
      { id: 'delete', title: 'How can you delete your data?', body: [
        [
          ['Your progress:', 'delete it yourself under Profile → Reset all progress. Your account, profile and subjects stay.'],
          ['Your account:', `you can delete it yourself under Profile → Delete my data, where you can first download a copy of your data. This deletes your account, your profile and all your learning data. If that does not work, write to ${CONTACT_EMAIL} from the email address you signed up with.`],
        ],
        'Error reports you have sent stay, but when your account is deleted we also delete the comment you wrote on them, and they are no longer linked to you.',
      ] },
      { id: 'rights', title: 'What are your rights?', body: [
        `You can ask us to show, correct or delete your data, to give you a copy, or to restrict how we use it, and you can object to its use. Write to ${CONTACT_EMAIL}.`,
        'If you feel we do not treat your data properly, you can complain to the Hungarian data protection authority (NAIH, naih.hu).',
      ] },
      { id: 'age', title: `If you are under ${MINIMUM_AGE_ALONE}`, body: [
        `If you are under ${MINIMUM_AGE_ALONE}, your parent or guardian has to create your account: from their own account (Profile → Children) they open a separate account for you, with no email address; you sign in with a code or a QR code. They give the consent to the use of your data, see a summary of your progress (study time, lessons done, quiz average, not your answers), can withdraw their consent (your account is then paused), ask for a copy of your data and delete your account. For help write to ${CONTACT_EMAIL}.`,
        'If we find out that someone signed up without this consent, we delete their account.',
      ] },
      { id: 'changes', title: 'If this policy changes', body: [
        'We publish changes here with the new date. If a change matters to you, we also tell you by email.',
      ] },
    ],
  },
}
