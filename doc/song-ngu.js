// Trang chương có Tiếng Việt, English và Song ngữ: chọn tiếng, nghe, bóng chạy theo chữ.
// Lựa chọn của người đọc dùng chung khóa "preface-" với Lời mở đầu, nên sang chương vẫn giữ nguyên.
const $ = s => document.querySelector(s), id = s => document.getElementById(s);
const save = (k, v) => { try { localStorage.setItem(k, v); } catch {} };
const get = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const fmt = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
const bai = $('article'), trang = location.pathname.split('/').pop().replace('.html', '');
const html = document.documentElement, viTitle = document.title, enTitle = $('meta[name=title-en]')?.content || viTitle;
const RATES = [.7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2];
const preferred = (navigator.languages?.[0] || navigator.language || 'en').toLowerCase().startsWith('vi') ? 'vi' : 'en';
let mode = get('preface-view', preferred);
if (!['vi', 'en', 'bi'].includes(mode)) mode = preferred;
let lang = mode === 'bi' ? get('preface-lang', preferred) : mode;
if (lang !== 'vi') lang = 'en';
let eng, rate = Math.min(8, Math.max(0, +get('preface-rate', 3) || 0)), size = +get('preface-size', innerWidth < 700 ? 18 : 20) || 18;
const tr = (vi, en) => eng ? en : vi;

id('may-doc').innerHTML = `<div id="msg" role="status"></div><div class="khay">
<div class="chu-nay rong"><span id="nowlabel"></span><strong id="nowword" aria-hidden="true">—</strong></div>
<div class="thanh rong"><span id="pos">0:00</span><input type="range" id="seek" min="0" max="1" value="0" step=".05"><span id="dur"></span></div>
<div><span id="mono"></span><select id="lang"><option value="en">English</option><option value="vi">Tiếng Việt</option></select></div>
<div class="nut-doc"><button type="button" id="prev"><svg viewBox="0 0 24 24"><path d="M5 4h2v16H5zM20 4L8 12l12 8z"/></svg></button><button type="button" id="play"><svg viewBox="0 0 24 24"><path id="icon"/></svg></button><button type="button" id="next"><svg viewBox="0 0 24 24"><path d="M17 4h2v16h-2zM4 4l12 8-12 8z"/></svg></button></div>
<div class="phai"><button type="button" id="follow"></button><div class="toc"><button type="button" id="minus">−</button><span id="rate"></span><button type="button" id="plus">+</button></div></div></div>`;
id('may-doc').hidden = false;

// Câu và chữ. Thời điểm từng chữ nằm trong tệp .chu.json, đếm khối h1-h4, p trong article và chữ theo khoảng trắng.
const cau = [...bai.querySelectorAll('.cau')].map(el => ({ el, vi: [], en: [] }));
const so = new Map(cau.map((c, i) => [c.el, i]));
const khoi = [...bai.querySelectorAll('h1,h2,h3,h4,p')];
const am = {}, san = {};
function tachChu(l, gio) {
  for (const [k, luc] of gio) {
    const el = khoi[k];
    if (!el) continue;
    const mau = [];
    const di = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, n => {
      const p = n.parentElement;
      if (p.closest('button') || (l === 'vi' ? p.closest('.en') : !p.closest('.en'))) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    });
    while (di.nextNode()) mau.push(di.currentNode);
    // Giữa hai câu tiếng Anh có khoảng trắng nằm ngoài .en: coi như hết chữ.
    const tu = [];
    let i = -1, trongChu = false, cauTruoc = null;
    for (const nut of mau) {
      const c = nut.parentElement.closest('.cau');
      if (c !== cauTruoc) { trongChu = false; cauTruoc = c; }
      const moi = document.createDocumentFragment(), bo = !!nut.parentElement.closest('sup');
      for (const m of nut.data.split(/(\s+)/)) {
        if (!m) continue;
        if (/^\s+$/.test(m)) { trongChu = false; moi.append(m); continue; }
        if (!trongChu) { i++; trongChu = true; }
        if (bo) { moi.append(m); continue; }
        const w = document.createElement('span');
        w.className = 'w'; w.textContent = m;
        moi.append(w);
        (tu[i] ||= { c, w: [] }).w.push(w);
      }
      nut.replaceWith(moi);
    }
    if (i + 1 !== luc.length) console.warn('Lệch chữ', l, k, i + 1, luc.length);
    tu.forEach((t, n) => {
      const a = i + 1 === luc.length ? luc[n] : n ? -1 : luc.find(x => x >= 0);
      if (t.c && a >= 0) cau[so.get(t.c)][l].push([a / 100, t.w]);
    });
  }
}
function nap(l) {
  if (!am[l]) {
    const a = am[l] = new Audio();
    a.preload = 'metadata';
    a.src = l === 'vi' ? bai.dataset.am : bai.dataset.amEn;
    a.onplaying = () => { if (a === audio) { render(); cancelAnimationFrame(raf); loop(); } };
    a.onpause = () => { if (a === audio) { render(); remember(); } };
    a.onended = () => { if (a === audio) { paint(null); render(); save('doc-' + trang, 0); } };
    a.onloadedmetadata = () => { if (a === audio) duration(); };
    a.ontimeupdate = () => { if (a === audio && document.hidden) remember(); };
    a.onerror = () => { if (a === audio) { id('msg').textContent = tr('Chưa tải được âm thanh. Kiểm tra mạng rồi bấm Nghe lại.', 'Audio unavailable. Check your connection and press Play again.'); render(); } };
    san[l] = fetch(a.src.replace(/\.m4a.*/, '.chu.json'), { cache: 'no-cache' })
      .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(g => tachChu(l, g));
    san[l].catch(e => { console.error(e); if (a === audio) id('msg').textContent = tr('Chưa tải được phần đồng bộ chữ. Tải lại trang để thử lại.', 'Word tracking did not load. Reload the page to try again.'); });
  }
  return am[l];
}
let audio, current = -1, word = null, follow = true, last = 0, raf = 0, cho = 0;
let tu = location.hash ? 0 : Math.min(cau.length - 1, +get('doc-' + trang, 0) || 0); // câu nghe dở lần trước
const batDau = i => cau[i]?.[lang][0]?.[0];
const coTieng = () => cau.map((c, i) => i).filter(i => batDau(i) !== undefined);

function duration() {
  const d = Number.isFinite(audio.duration) ? audio.duration : 0;
  id('seek').max = d || 1; id('dur').textContent = d ? fmt(d) : '';
}
function setRate(d = 0) {
  rate = Math.max(0, Math.min(8, rate + d));
  audio.defaultPlaybackRate = audio.playbackRate = RATES[rate];
  id('rate').textContent = (RATES[rate] + '×').replace('.', eng ? '.' : ',');
  id('minus').disabled = !rate; id('plus').disabled = rate === 8;
  save('preface-rate', rate);
}
function setSize(d = 0) {
  size = Math.min(34, Math.max(14, size + d));
  document.body.style.setProperty('--size', size + 'px');
  save('preface-size', size);
}
function track(v) {
  follow = v;
  id('follow').textContent = v ? tr('✓ Tự cuộn', '✓ Auto-scroll') : tr('↥ Về câu đang đọc', '↥ Back to reading');
  id('follow').classList.toggle('ve-cau', !v);
  if (v) show(true);
}
function show(ep = false) {
  if (!follow || current < 0 || id('contents').open || html.classList.contains('talk-open')) return;
  const top = $('.dau').offsetHeight + 10, bottom = innerHeight - id('may-doc').offsetHeight - 40, h = bottom - top;
  let b = cau[current].el.getBoundingClientRect();
  if (b.height > h && word) b = word[0].getBoundingClientRect();
  if (ep || ((b.top < top - 2 || b.bottom > bottom) && performance.now() - last > 720)) {
    last = performance.now();
    const y = current === coTieng()[0] ? 0 : scrollY + b.top - top - Math.max(0, Math.min((h - b.height) * .48, h * .23));
    scrollTo({ top: y, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' });
  }
}
function paint(w) {
  if (w === word) return;
  word?.forEach(x => x.classList.remove('on'));
  word = w;
  word?.forEach(x => x.classList.add('on'));
  id('nowword').textContent = word ? word.map(x => x.textContent).join('') : '—';
}
function tick(t, ep = false) {
  let j = -1;
  for (let i = 0; i < cau.length; i++) { const a = batDau(i); if (a === undefined) continue; if (a <= t + .001 || j < 0) j = i; else break; }
  if (j < 0) return;
  const doi = j !== current;
  if (doi) { cau[current]?.el.classList.remove('dang'); current = j; cau[j].el.classList.add('dang'); }
  let w = cau[j][lang][0][1];
  for (const [a, x] of cau[j][lang]) { if (a > t + .001) break; w = x; }
  paint(w);
  id('pos').textContent = fmt(t); id('seek').value = t;
  if (doi) remember();
  if (ep || !audio.paused) show(ep);
}
function loop() { tick(audio.currentTime); if (!audio.paused && !document.hidden) raf = requestAnimationFrame(loop); }
function render() {
  const p = audio.paused;
  id('icon').setAttribute('d', p ? 'M6 3L21 12 6 21Z' : 'M5 4H10V20H5ZM14 4H19V20H14Z');
  id('play').setAttribute('aria-label', p ? tr('Nghe', 'Play') : tr('Tạm dừng', 'Pause'));
}
function play() {
  id('msg').textContent = '';
  if (audio.error) { const t = audio.currentTime; audio.load(); audio.currentTime = t; }
  setRate();
  (window.ttwMusic?.narrate(audio) ?? audio.play()).catch(e => { if (e.name !== 'AbortError') id('msg').textContent = tr('Bấm Nghe để thử lại.', 'Press Play to try again.'); });
}
function go(t, run) { audio.currentTime = t; tick(t); track(true); if (run) play(); }
function remember() { save('doc-' + trang, audio.ended ? 0 : current < 0 ? tu : current); }

function localize() {
  eng = mode === 'en' || (mode === 'bi' && preferred === 'en');
  document.body.dataset.mode = mode;
  html.lang = eng ? 'en' : 'vi';
  document.title = mode === 'en' ? enTitle : viTitle;
  for (const b of document.querySelectorAll('[data-m]')) {
    b.setAttribute('aria-pressed', b.dataset.m === mode);
    if (b.dataset.m === 'bi') b.textContent = tr('Song ngữ', 'Bilingual');
  }
  id('nowlabel').textContent = tr('Đang đọc', 'Current word');
  id('mono').textContent = tr('Tiếng Việt', 'English');
  id('lang').value = lang;
  const nhan = { sm: ['Giảm cỡ chữ', 'Smaller text'], lg: ['Tăng cỡ chữ', 'Larger text'], seek: ['Tua bản đọc', 'Seek'], lang: ['Giọng đọc', 'Narration'],
    prev: ['Câu trước', 'Previous sentence'], next: ['Câu sau', 'Next sentence'], minus: ['Đọc chậm hơn', 'Slower'], plus: ['Đọc nhanh hơn', 'Faster'], close: ['Đóng', 'Close'] };
  for (const [k, v] of Object.entries(nhan)) id(k).setAttribute('aria-label', tr(...v));
  $('.modes').setAttribute('aria-label', tr('Chế độ hiển thị', 'Reading mode'));
  duration(); setRate(); render(); track(follow);
}
async function change(m, l) {
  const run = audio && !audio.paused || !!window.ttwMusic?.waiting(), doiTieng = l !== lang || !audio, i = current < 0 ? tu : current, lan = ++cho;
  if (doiTieng) { window.ttwMusic?.cancel(); audio?.pause(); paint(null); }
  mode = m; lang = l;
  audio = nap(l);
  save('preface-view', mode); save('preface-lang', lang);
  localize();
  if (!doiTieng) return;
  id('pos').textContent = '0:00';
  await san[l].catch(() => {});
  if (lan !== cho) return;
  const t = batDau(i) ?? batDau(coTieng().find(x => x >= i) ?? -1);
  if (t !== undefined && i > (coTieng()[0] ?? 0)) { audio.currentTime = t; tick(t); track(true); } else tick(0); // đầu bài: chưa nghe thì chưa tô chữ
  if (!run && !audio.currentTime) paint(null);
  if (run) play();
}

for (const b of document.querySelectorAll('[data-m]')) b.onclick = () => change(b.dataset.m, b.dataset.m === 'bi' ? lang : b.dataset.m);
id('lang').onchange = e => change('bi', e.target.value);
id('play').onclick = () => { if (window.ttwMusic?.cancel()) return; if (!audio.paused) audio.pause(); else { if (audio.ended) audio.currentTime = 0; track(true); play(); } };
id('seek').oninput = e => go(+e.target.value, false);
const buoc = d => { const ds = coTieng(), i = ds[Math.max(0, Math.min(ds.length - 1, ds.indexOf(current) + d))]; if (i !== undefined) go(batDau(i), false); };
id('prev').onclick = () => buoc(-1);
id('next').onclick = () => buoc(1);
id('follow').onclick = () => track(!follow);
id('minus').onclick = () => setRate(-1); id('plus').onclick = () => setRate(1);
id('sm').onclick = () => setSize(-2); id('lg').onclick = () => setSize(2);
bai.addEventListener('click', e => {
  const c = e.target.closest('.cau');
  if (!c || e.target.closest('a,button') || !getSelection().isCollapsed) return;
  const t = batDau(so.get(c));
  if (t !== undefined) go(t, true);
});
// Nút ↩ ở chú thích: về đúng chỗ dẫn trong thứ tiếng đang hiện.
bai.addEventListener('click', e => {
  const a = e.target.closest('a.ve');
  if (!a || mode !== 'en') return;
  const dich = id(a.hash.slice(1) + '-en');
  if (dich) { e.preventDefault(); track(false); dich.scrollIntoView({ block: 'center' }); }
});

// Mục lục của chương
const hop = id('contents');
id('menu').onclick = () => hop.showModal();
id('close').onclick = () => hop.close();
hop.onclick = e => { if (e.target === hop) hop.close(); };
for (const h of bai.querySelectorAll('h2[id],h3[id]')) {
  const c = h.querySelector('.cau');
  if (!c) continue;
  const b = document.createElement('button');
  b.type = 'button';
  for (const l of ['vi', 'en']) { const s = document.createElement('span'); s.className = l; if (l === 'en') s.lang = l; s.textContent = c.querySelector('.' + l).textContent; b.append(s); }
  b.onclick = () => {
    hop.close();
    const t = batDau(so.get(c));
    if (t !== undefined) go(t, !audio.paused); else { track(false); h.scrollIntoView(); }
  };
  id('ds-muc').append(b);
}

for (const ten of ['wheel', 'touchmove', 'keydown']) addEventListener(ten, e => {
  if (e.target.closest?.('footer,header.dau,dialog') || (ten === 'keydown' && !/^(ArrowUp|ArrowDown|PageUp|PageDown|Home|End)$/.test(e.key))) return;
  if (!audio.paused && follow) track(false);
}, { passive: true });
addEventListener('pagehide', remember);
document.addEventListener('visibilitychange', () => { if (!document.hidden) { cancelAnimationFrame(raf); loop(); } });
new ResizeObserver(([d]) => html.style.setProperty('--cao-dau', d.target.offsetHeight + 'px')).observe($('.dau'));

// Nhạc nền nhỏ dần trước khi giọng đọc bắt đầu.
document.addEventListener('DOMContentLoaded', () => window.ttwMusic?.connect(() => audio));
setSize();
change(mode, lang);
import('/assets/binh-luan.js?v=5').catch(() => {});
if (navigator.mediaSession && window.MediaMetadata) navigator.mediaSession.metadata = new MediaMetadata({ title: viTitle.split(' | ')[0], artist: 'William', album: 'Học thuyết Cái toàn thể phi thời gian' });
