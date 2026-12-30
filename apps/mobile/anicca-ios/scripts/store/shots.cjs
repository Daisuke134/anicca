// Makes the App Store pictures for every language in one go: node shots.cjs OUT [lang,lang]
// The words on the phone come from the app's own script and the pictures from the app's own assets, so a change
// there is a rerun here. Only the captions live beside this file. Design approved by the owner on 2026-12-25.
const fs = require('fs'), path = require('path')
const app = path.join(__dirname, '../../aniccaios')
const out = process.argv[2]
const captions = JSON.parse(fs.readFileSync(path.join(__dirname, 'captions.json')))
const langs = process.argv[3] ? process.argv[3].split(',') : Object.keys(captions)
const lines = Object.fromEntries(JSON.parse(fs.readFileSync(app + '/V13/Elder/elder-script.json')).map(l => [l.id, l]))
const art = n => { const d = `${app}/V13/Assets.xcassets/${n}.imageset`; const f = fs.readdirSync(d).find(f => /\.(png|webp|jpg)$/.test(f)); return `data:image/${path.extname(f).slice(1)};base64,` + fs.readFileSync(`${d}/${f}`).toString('base64') }
const room = { morning: art('elder-room-morning'), outdoors: art('elder-room-outdoors') }, elder = art('v13-blink')
const icon = 'data:image/png;base64,' + fs.readFileSync(app + '/Assets.xcassets/AppIcon.appiconset/icon-1024.png').toString('base64')
// The names of the four records are written in ElderTracker, so read them there.
const tracker = fs.readFileSync(app + '/V13/Elder/ElderRoomView.swift', 'utf8').split('struct ElderTracker')[1]
const tile = (id, l) => tracker.match(new RegExp(`tile\\("${id}", L10n\\.t6\\(.*?\\b${l.replace('-', '')}: "([^"]+)"`))[1]
const day = { ja: '水曜日', en: 'Wednesday', es: 'Miércoles', fr: 'Mercredi', de: 'Mittwoch', 'pt-BR': 'Quarta-feira', ko: '수요일' }
const T = Object.fromEntries(langs.map(l => [l, [...['aware', 'sit', 'deed', 'precepts'].map(id => tile(id, l)), `12${l == 'ja' || l == 'ko' ? '' : ' '}${lines['ui.minutes'][l]}`, day[l], l == 'ja' ? 'アニッチャ' : 'Anicca']]))
const glass = `<svg class="cup" viewBox="0 0 150 140"><path d="M75 28H121L112 122Q110 128 100 128H75L82 104L71 80L83 54Z" fill="#8fc7dc"/><path d="M29 28H75L83 54L71 80L82 104L75 128H50Q40 128 38 122Z" fill="#c3e6f0"/><ellipse cx="75" cy="28" rx="46" ry="10" fill="#e9f8fc"/><ellipse cx="75" cy="30" rx="38" ry="7" fill="#5aa7c4"/><path d="M75 36L83 54L71 80L82 104L75 128" fill="none" stroke="#1f3f4d" stroke-width="3"/></svg>`
const body = 'M62 42H138Q136 56 152 68Q178 88 178 122Q178 174 134 182H66Q22 174 22 122Q22 88 48 68Q64 56 62 42Z'
const jar = `<svg class="jar" viewBox="0 0 200 190"><clipPath id="c"><path d="${body}"/></clipPath><path d="${body}" fill="#3a2620"/><path d="M0 70Q50 60 100 70T200 70V190H0Z" fill="#7cc4dc" clip-path="url(#c)"/><path d="${body}" fill="none" stroke="#b56a45" stroke-width="9"/><ellipse cx="100" cy="40" rx="44" ry="9" fill="#e0a678"/><ellipse cx="100" cy="40" rx="34" ry="6" fill="#3a2620"/></svg>`
function phone(kind, l, time) {
  const s = id => lines[id][l], t = T[l], tiles = `<div class="tr">${[3, t[4], 1, '5/5'].map((v, i) => `<div>${t[i]}<b>${v}</b></div>`).join('')}</div>`
  const bar = `<div class="sb"><span>${time}</span><i></i><svg width="25" height="13" viewBox="0 0 25 13"><rect x=".7" y=".7" width="21" height="11.6" rx="3.4" fill="none" stroke="#fff"/><rect x="2.5" y="2.5" width="15" height="8" rx="2" fill="#fff"/></svg></div>`
  if (kind == 'jar') return `<div class="ph green">${bar}<h2>${s('ui.jar')}</h2>${jar}<div class="n">7</div><b>${s('ui.inrow')}</b><div class="dots">${[1, 2, 3, 4, 5, 6, 7].map(n => `<i>${n}</i>`).join('')}</div><p>${s('jar.more').replace(/。(?=.)/g, '。<br>')}</p><button>${s('ui.next')}</button></div>`
  if (kind == 'bell') return `<div class="ph lock" style="background-image:linear-gradient(#0007,#0007),url(${room.morning})"><div class="day">${t[5]}</div><div class="clock">${time}</div><img class="el" src="${elder}"><div class="act"><div>${s('ui.aware')}</div><div>${s('ui.later')}</div></div></div>`
  const sit = kind == 'sit'
  return `<div class="ph" style="background:${sit ? '#7a432b' : '#7a432b'}"><div class="room" style="background-image:url(${room[sit ? 'outdoors' : 'morning']})">${bar}${tiles}${sit ? '<svg class="ring" viewBox="0 0 200 200"><circle cx="100" cy="100" r="92" stroke="#ffffff55"/><circle cx="100" cy="100" r="92" stroke="#e6a23c" stroke-dasharray="190 578" transform="rotate(-90 100 100)"/></svg>' : glass}<img class="el${sit ? ' mid' : ''}" src="${elder}"></div><p class="say">${s(sit ? 'sit.breath.2' : 'sermon.glass.3')}</p>${sit ? `<button class="w">${s('ui.stop')}</button>` : ''}</div>`
}
// The bell's words, as far as the notification shows them.
const bell = l => { const p = lines['bell.open'][l].split(/(?<=[。？?.!])\s*/).filter(Boolean); return p.slice(0, l == 'es' || l == 'de' ? 3 : 2).join(l == 'ja' ? '' : ' ') }
// Zen Maru Gothic has no Korean letters.
const font = l => l == 'ko' ? 'Jua' : 'Zen Maru Gothic'
const css = `*{box-sizing:border-box;margin:0}body{width:430px;height:932px;overflow:hidden;position:relative;font:700 17px/1.55 var(--font),"Hiragino Maru Gothic ProN",sans-serif;color:#fff;text-align:center}
h1{font-weight:900;font-size:43px;line-height:1.24;white-space:pre-line;text-wrap:balance;position:absolute;left:26px;right:26px;top:52px;-webkit-text-stroke:.6px}h1.b{top:auto;bottom:64px}
.f{position:absolute;left:33px;width:364px;border:9px solid #17181d;border-radius:58px;box-shadow:0 18px 40px #0005;overflow:hidden;height:788px;background:#17181d}.ph{height:100%;display:flex;flex-direction:column;align-items:center;position:relative;border-radius:49px;overflow:hidden}
.room{width:100%;height:60%;background:48% 50%/cover;position:relative}.sb{position:absolute;top:0;left:0;right:0;height:46px;display:flex;justify-content:space-between;align-items:center;padding:8px 28px 0;font-size:14px;z-index:2}.sb i{width:104px;height:31px;border-radius:20px;background:#000}
.tr{position:absolute;top:56px;left:10px;right:10px;display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.tr div{background:#e6a23c;color:#1f212b;border-radius:14px;font-size:12px;line-height:1.3;padding:6px 1px;white-space:nowrap}.tr b{display:block;font-size:17px;font-weight:900}
.el{position:absolute;bottom:-46px;left:-32px;width:246px}.el.mid{left:50%;margin-left:-123px}.cup{position:absolute;right:14px;bottom:2px;width:146px}.ring{position:absolute;left:50%;bottom:-10px;width:280px;margin-left:-140px}.ring circle{fill:none;stroke-width:6;stroke-linecap:round}
.say{font-size:21px;font-weight:900;line-height:1.6;padding:22px 20px 0;text-wrap:balance;word-break:auto-phrase}button{font:900 18px/1 var(--font),sans-serif;border:0;border-radius:40px;padding:19px 34px;background:#e6a23c;color:#1f212b;box-shadow:0 5px 0 #a06f22;position:absolute;bottom:34px}button.w{background:#fff;box-shadow:0 5px 0 #c9c2ba}
.green{background:#1b3b2b;padding:58px 22px 0}.green h2{font-size:24px;font-weight:900}.jar{width:206px;margin-top:10px}.n{font-size:66px;font-weight:900;line-height:1.1}.green b{font-size:19px}.dots{display:flex;gap:9px;margin:14px 0}.dots i{font-style:normal;width:33px;height:33px;border-radius:50%;background:#7cc4dc;color:#1f212b;font-size:14px;line-height:33px}.green p{font-size:18px;text-wrap:balance;word-break:auto-phrase}
.lock{background-size:cover;background-position:48% 50%}.day{margin-top:118px;font-size:19px}.clock{font-size:80px;line-height:1.05}.lock .el{left:50%;margin-left:-115px;bottom:20px;width:230px;filter:brightness(.5)}.act{position:absolute;top:484px;width:322px;border-radius:0 0 18px 18px;background:#f0eff1;color:#1f212b;font-size:17px;padding-top:12px;z-index:1}.act div{padding:9px;border-top:1px solid #0001}.act div:first-child{border:0}
.nt{position:absolute;left:14px;right:14px;top:206px;background:#fff;color:#1f212b;border-radius:26px;box-shadow:0 14px 34px #0006;display:flex;gap:16px;align-items:center;text-align:left;padding:18px;height:168px;z-index:3;font-size:19px;line-height:1.45}.nt img{width:60px;border-radius:14px}.nt small{display:block;font-size:15px}.nt span{text-wrap:balance;word-break:auto-phrase}`
const S = (l, i) => { const h = `<h1 class="${i == 1 ? 'b' : ''}">${captions[l][i]}</h1>`; return [
  `<body style="background:#f4c451;color:#1f212b">${h}<div class="f" style="top:254px;color:#fff">${phone('glass', l, '7:10')}</div>`,
  `<body style="background:#33243f">${h}<div class="f" style="top:-122px;height:782px">${phone('bell', l, '9:40')}</div><div class="nt"><img src="${icon}"><span><small>${T[l][6]}</small>${bell(l)}</span></div>`,
  `<body style="background:radial-gradient(circle at 50% 66%,#2f6b49 0 330px,#1b3b2b 331px)">${h}<div class="f" style="top:232px;height:690px;transform:rotate(-4deg) scale(.94)">${phone('sit', l, '10:40')}</div>`,
  `<body style="background:#7cc4dc;color:#10333f">${h}<div class="f" style="top:254px;color:#fff;height:668px">${phone('jar', l, '20:50')}</div>`][i] }
;(async () => {
  fs.mkdirSync(out, { recursive: true })
  const { chromium } = require(require('child_process').execSync('npm root -g').toString().trim() + '/playwright')
  const b = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome' })
  let bad = 0
  await Promise.all(langs.map(async l => {
    const p = await b.newPage({ viewport: { width: 430, height: 932 }, deviceScaleFactor: 3 })
    for (let i = 0; i < 4; i++) {
      await p.setContent(`<!DOCTYPE html><html lang="${l}"><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=${l == 'ko' ? 'Jua' : 'Zen+Maru+Gothic:wght@700;900'}&display=block"><style>:root{--font:"${font(l)}"}:lang(ko){font-synthesis:none;word-break:keep-all}${css}</style>${S(l, i)}</html>`, { waitUntil: 'networkidle' })
      const wrong = await p.evaluate(async font => {
        await document.fonts.ready
        const no = []
        for (const w of [700, 900]) if (!(await document.fonts.load(`${w} 20px "${font}"`, document.body.textContent)).length) no.push('font ' + w)
        const box = e => e.getBoundingClientRect(), hits = (a, b) => a && b && box(a).bottom > box(b).top + 1 && box(a).top < box(b).bottom - 1
        const q = s => document.querySelector(s), h = q('h1')
        if (box(h).height > 170) no.push('caption over three lines')
        if (h.textContent.includes('\n') && box(h).height > 120) no.push('caption breaks twice')
        if (h.scrollWidth > h.clientWidth + 1) no.push('caption too wide')
        if (!h.classList.contains('b') && hits(h, q('.f'))) no.push('caption over the phone')
        if (h.classList.contains('b') && hits(h, q('.f'))) no.push('caption over the phone')
        if (hits(q('.ph p'), q('.ph button'))) no.push('words over the button')
        if (hits(q('.nt'), q('.act div'))) no.push('notification over its buttons')
        for (const e of document.querySelectorAll('.tr div,.act div,.green b')) if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth) no.push('cut: ' + e.textContent)
        const n = q('.nt'); if (n && box(q('.nt span')).height > 150) no.push('notification too long')
        return no
      }, font(l))
      if (wrong.length) { bad++; console.log('NG', l, i + 1, wrong.join(', ')) }
      await p.screenshot({ path: `${out}/${l}${i + 1}.png` })
    }
  }))
  await b.close(); console.log(langs.length * 4, 'pictures,', bad, 'with a problem'); process.exit(bad ? 1 : 0)
})()
