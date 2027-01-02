import {addPanel} from './khung-binh-luan.js?v=5';

const root = document.getElementById('binh-luan');
const home = root.hasAttribute('data-home');
const topic = home || root.hasAttribute('data-index') ? 'chung' : location.pathname.split('/').pop().replace(/^chuong-|\.html$/g, '');
const url = 'https://thetimelesswhole-binh-luan.chuy-n-gia-l-8807.chatgpt.site/v1/comments?topic=' + encodeURIComponent(topic);
const css = document.createElement('link');
css.rel = 'stylesheet';
css.href = '/assets/binh-luan.css?v=4';
const readyCSS = new Promise(resolve => { css.onload = css.onerror = resolve; });
document.head.append(css);
// Avoid shifting section links while the button styles are still loading.
await readyCSS;
const tr = (vi,en) => document.documentElement.lang === 'en' ? en : vi;
const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};

const box = node('div','','reader-talk');
if (home) root.append(box);
else root.replaceChildren(root.querySelector('h2'),box);
// Only fixed UI is HTML. Reader-provided content is always placed in text nodes.
box.innerHTML = `
<div class="talk-mail">
  <a>
    <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round">
      <rect x="2" y="4" width="20" height="16" rx="3"/><path d="m3 6 9 7 9-7"/>
    </svg>
    <span><strong></strong><span class="talk-address">dinhvibds@gmail.com</span></span>
  </a>
  <button type="button">
    <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round">
      <rect x="8" y="8" width="13" height="13" rx="2"/><path d="M4 16a2 2 0 0 1-1-2V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 1"/>
    </svg>
    <span role="status"></span>
  </button>
</div>
<form>
  <label for="talk-text"></label>
  <div class="talk-reply" hidden><span></span><button type="button" data-cancel></button></div>
  <div class="talk-context" hidden>
    <span></span>
    <button type="button" aria-label="Bỏ mục đang chọn" title="Bình luận chung cho cả chương">×</button>
  </div>
  <div class="talk-editor">
    <textarea id="talk-text" maxlength="2000" rows="3" required></textarea>
    <input class="talk-name" maxlength="50" autocomplete="off" type="text">
    <div class="talk-bar">
      <span class="talk-counter"></span>
      <button type="submit"></button>
    </div>
  </div>
  <div class="talk-note"></div>
</form>
<div class="talk-message" role="status"></div>
<div class="talk-undos" aria-live="polite"></div>
<div class="talk-tools"><strong></strong><button type="button" data-refresh></button></div>
<div class="talk-status" role="status"></div>
<div class="talk-items"></div>
<button type="button" data-more hidden></button>
`;
const $ = selector => box.querySelector(selector);
const input = $('textarea'), name = $('.talk-name'), submit = $('button[type=submit]');
const notice = $('.talk-status'), message = $('.talk-message'), items = $('.talk-items');
const more = $('[data-more]'), refresh = $('[data-refresh]'), replyBar = $('.talk-reply');
let rows = [], reply = null, cursor = null, busy = false, version = 0, attempt;
const key = 'comment-draft:' + topic;
const context = $('.talk-context');
const headings = new Map();
function shown(element) {
  const copy = element?.cloneNode(true);
  copy?.querySelectorAll('button').forEach(b => b.remove());
  if (copy?.querySelector('.en')) copy.querySelectorAll(document.documentElement.lang === 'en' ? '.vi' : '.en').forEach(n => n.remove());
  return copy?.textContent.trim().replace(/\s+/g,' ') || '';
}
for (const element of document.querySelectorAll('article :is(h2,h3):is([id^="muc-"],[id^="y-"])')) {
  // Trang song ngữ có cả hai thứ tiếng trong tiêu đề, chỉ lấy thứ tiếng đang hiện.
  headings.set(element.id,{element,get label() { return shown(element); }});
}
let anchor = '';
const address = $('.talk-address').textContent;
const mailLink = $('.talk-mail a'), copyMail = $('.talk-mail button');
const authorLink = document.querySelector('.author a[href^="mailto:"]');
const chapter = () => shown(document.querySelector('.ten .chuong'));
const pageURL = document.querySelector('link[rel="canonical"]')?.href || location.origin + location.pathname;
function updateMail() {
  // Only include the published page and heading. Keep comment drafts and names out of email.
  const page = chapter() || tr('Học thuyết Cái Toàn Thể Phi Thời Gian','The Timeless Whole');
  const subject = tr('Trao đổi về ','Discussion of ') + page + (anchor ? ' – ' + headings.get(anchor).label : '');
  const link = pageURL + (anchor ? '#' + anchor : '');
  mailLink.href = 'mailto:' + address + '?subject=' + encodeURIComponent(subject) +
    '&body=' + encodeURIComponent('\r\n\r\n' + link);
  if (authorLink) authorLink.href = mailLink.href;
}
let copyTimer;
copyMail.onclick = async () => {
  try {
    await navigator.clipboard.writeText(address);
    clearTimeout(copyTimer);
    copyMail.querySelector('span').textContent = tr('Đã chép','Copied');
    copyTimer = setTimeout(() => { copyMail.querySelector('span').textContent = ''; }, 2200);
  } catch {
    window.prompt(tr('Sao chép địa chỉ email của William','Copy William’s email address'),address);
  }
};
function setAnchor(id) {
  anchor = headings.has(id) ? id : '';
  updateMail();
  context.hidden = !anchor;
  context.querySelector('span').textContent = anchor ? headings.get(anchor).label : '';
  context.querySelector('button').hidden = !!reply;
}
context.querySelector('button').onclick = () => {
  if (busy) return;
  setAnchor('');
  draft();
  input.focus();
};
try {
  input.value = sessionStorage.getItem(key) || '';
  name.value = sessionStorage.getItem('comment-name') || '';
  if (input.value) setAnchor(sessionStorage.getItem(key + ':anchor'));
} catch {}

async function call(data, before) {
  const control = new AbortController();
  const timer = setTimeout(() => control.abort(), 18000);
  try {
    const response = await fetch(url + (before ? '&before=' + encodeURIComponent(before) : ''), {
      method: data ? 'POST' : 'GET', body: data ? new URLSearchParams(data) : undefined,
      signal:control.signal, credentials:'omit', referrerPolicy:'no-referrer', cache:'no-store'
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    return result;
  } finally { clearTimeout(timer); }
}
function errorText(err) {
  if (err.message === 'limit') return tr('Bạn thao tác liên tục. Vui lòng thử lại sau một phút.','Please wait a minute and try again.');
  if (err.message === 'reply') return tr('Bình luận gốc đã bị xóa. Hủy trả lời để gửi thành ý kiến riêng.','Original comment removed. Cancel the reply to post independently.');
  if (err.message === 'expired') return tr('Đã hết thời gian hoàn tác.','The undo period has ended.');
  return tr('Chưa thực hiện được. Vui lòng thử lại.','Could not complete the action. Please try again.');
}
function draft() {
  const count = input.value.length;
  $('.talk-counter').textContent = count + ' / 2.000';
  submit.disabled = busy || !input.value.trim();
  try {
    if (count) sessionStorage.setItem(key,input.value);
    else sessionStorage.removeItem(key);
    if (count && anchor) sessionStorage.setItem(key + ':anchor',anchor);
    else sessionStorage.removeItem(key + ':anchor');
    sessionStorage.setItem('comment-name',name.value);
  } catch {}
}
input.oninput = name.oninput = draft;
function respond(row) {
  if (busy) return;
  reply = row;
  replyBar.hidden = !row;
  replyBar.querySelector('span').textContent = row ? tr('Trả lời ','Replying to ') + row.name : '';
  setAnchor(row?.anchor);
  draft();
  input.focus({preventScroll:true});
  if (row) panel.top();
}
$('[data-cancel]').onclick = () => respond(null);
function labels() {
  $('.talk-mail strong').textContent = tr('Gửi email cho tác giả','Email the author');
  copyMail.title = tr('Sao chép địa chỉ email','Copy email address');
  copyMail.setAttribute('aria-label',copyMail.title);
  updateMail();
  $('label').textContent = tr('Bình luận công khai','Public comment');
  input.placeholder = tr('Chia sẻ suy nghĩ hoặc đặt câu hỏi…','Share a thought or ask a question…');
  name.placeholder = tr('Tên hiển thị (không bắt buộc)','Display name (optional)');
  name.setAttribute('aria-label',name.placeholder);
  submit.textContent = busy ? tr('Đang gửi…','Sending…') : tr('Gửi bình luận','Post comment');
  $('[data-cancel]').textContent = tr('Hủy','Cancel');
  refresh.textContent = tr('Làm mới','Refresh');
  $('.talk-tools strong').textContent = tr('Bình luận mới nhất','Latest comments');
  $('.talk-note').textContent = tr('Không cần đăng nhập. Mọi người đều có thể đọc, trả lời và xóa từng bình luận.',
    'No sign-in needed. Anyone can read, reply to or delete individual comments.');
  more.textContent = tr('Xem thêm bình luận','More comments');
  input.readOnly = name.readOnly = busy;
  draft();
}
function draw() {
  items.replaceChildren();
  const names = new Map(rows.map(r => [r.id,r.name]));
  for (const row of rows) {
    const entry = node('div','','talk-item');
    const header = node('div','','talk-meta');
    const date = new Date(row.sent);
    const time = node('time',date.toLocaleString(tr('vi-VN','en-GB'),{dateStyle:'short',timeStyle:'short'}));
    time.dateTime = date.toISOString();
    header.append(node('strong',row.name),time);
    entry.append(header);
    if (row.reply) entry.append(node('small',tr('Trả lời ','In reply to ') +
      (names.get(row.reply) || row.parent || tr('bình luận trước','an earlier comment'))));
    const section = headings.get(row.anchor);
    if (section) {
      const link = node('a',section.label,'talk-source');
      link.href = '#' + section.element.id;
      link.title = 'Đọc lại ý này';
      link.onclick = event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        panel.dismiss();
        if (location.hash === link.hash) section.element.scrollIntoView({block:'start'});
      };
      entry.append(link);
    }
    entry.append(node('p',row.body));
    const answer = node('button',tr('Trả lời','Reply'));
    answer.onclick = () => respond(row);
    const remove = node('button',tr('Xóa','Delete'));
    remove.onclick = () => removeRow(row,remove);
    entry.append(answer,remove);
    items.append(entry);
  }
  more.hidden = !cursor;
  notice.textContent = rows.length ? '' : tr('Mời bạn viết bình luận đầu tiên.','Be the first to comment.');
}
function changed() {
  version++;
  refresh.disabled = more.disabled = false;
  draw();
}
async function load(append=false) {
  const current = ++version;
  refresh.disabled = more.disabled = true;
  notice.textContent = tr('Đang tải bình luận…','Loading comments…');
  try {
    const page = await call(null,append ? cursor : null);
    if (current !== version) return;
    const keep = append ? rows : [];
    const ids = new Set(keep.map(r => r.id));
    rows = keep.concat(page.rows.filter(r => !ids.has(r.id)));
    cursor = page.next;
    draw();
  } catch {
    if (current === version) notice.textContent = tr('Chưa tải được bình luận. Bấm Làm mới để thử lại.','Could not load comments. Select Refresh to retry.');
  } finally { if (current===version) refresh.disabled = more.disabled = false; }
}
refresh.onclick = () => load();
more.onclick = () => load(true);

async function removeRow(row,button) {
  if (!confirm(tr('Xóa bình luận này với tất cả người đọc? Bạn có 30 giây để hoàn tác.',
    'Delete this comment for everyone? You can undo this for 30 seconds.'))) return;
  button.disabled = true;
  try {
    const {token} = await call({action:'remove',id:row.id});
    const slot = rows.findIndex(r=>r.id===row.id);
    rows = rows.filter(r => r.id !== row.id);
    rows.forEach(r => { if (r.reply === row.id) r.parent = null; });
    if (reply?.id === row.id) respond(null);
    changed();
    message.textContent = '';
    const banner = node('div','','talk-undo');
    const undo = node('button',tr('Hoàn tác','Undo'));
    banner.append(node('span',tr('Đã xóa bình luận.','Comment deleted.')),undo);
    $('.talk-undos').prepend(banner);
    banner.scrollIntoView({block:'nearest'});
    const timer = setTimeout(() => banner.remove(),30000);
    undo.onclick = async () => {
      undo.disabled = true;
      try {
        await call({action:'restore',id:row.id,token});
        clearTimeout(timer);
        banner.remove();
        if (!rows.some(r=>r.id===row.id)) rows.splice(Math.max(0,slot),0,row);
        changed();
        message.textContent = tr('Đã khôi phục bình luận.','Comment restored.');
      } catch (err) { undo.disabled = false; message.textContent = errorText(err); }
    };
  } catch (err) {
    button.disabled = false;
    if (err.message==='missing') await load();
    else { message.textContent = errorText(err); message.scrollIntoView({block:'nearest'}); }
  }
}

$('form').onsubmit = async event => {
  event.preventDefault();
  const body = input.value.trim();
  if (!body || busy) return;
  busy = true;
  labels();
  const data = {action:'post',body,name:name.value.trim(),reply:reply?.id || '',anchor};
  const fingerprint = JSON.stringify(data);
  if (attempt?.fingerprint !== fingerprint) attempt = {id: crypto.randomUUID(),fingerprint};
  try {
    const result = await call({...data,id:attempt.id});
    result.parent = reply?.name;
    rows = [result,...rows.filter(r=>r.id!==result.id)];
    attempt = null;
    input.value = '';
    reply = null;
    replyBar.hidden = true;
    setAnchor('');
    changed();
    message.textContent = tr('Đã đăng bình luận.','Comment posted.');
    message.scrollIntoView({block:'nearest'});
  } catch (err) {
    message.textContent = errorText(err);
  } finally { busy = false; labels(); }
};
let started = false;
function start() {
  if (!started) { started = true; load(); }
}
const panel = addPanel({
  root,box,headings,tr,shown,
  onOpen(section) {
    if (section && !busy) {
      reply = null;
      replyBar.hidden = true;
      setAnchor(section);
      message.textContent = '';
      draft();
    }
    start();
  },
  onClose() {
    if (!input.value && !busy) {
      reply = null;
      replyBar.hidden = true;
      setAnchor('');
    }
  }
});
labels();
// The form and its styles can arrive after the browser has followed the fragment.
if (!home && location.hash === '#binh-luan') {
  const loaded = document.readyState === 'complete' ? Promise.resolve() :
    new Promise(resolve => window.addEventListener('load', resolve, {once:true}));
  loaded.then(() => {
    if (location.hash === '#binh-luan' && !box.contains(document.activeElement)) {
      root.scrollIntoView({block:'start'});
    }
  });
}
new MutationObserver(() => { labels(); panel.labels(); if (started && !refresh.disabled) draw(); }).observe(
  document.documentElement,{attributes:true,attributeFilter:['lang']});
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([event]) => {
    if (event.isIntersecting) { observer.disconnect(); start(); }
  }, {rootMargin:'500px'});
  observer.observe(box);
} else start();
