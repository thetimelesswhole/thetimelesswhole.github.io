(() => {
  'use strict';
  const root = document.documentElement;
  const $ = selector => document.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const nav = $('#nav');
  const menu = $('#toggle');
  const dialog = $('dialog[aria-labelledby="finder-title"]');
  const input = dialog.querySelector('input');
  const chapters = all('[data-pdf]');
  const navLinks = all('#nav a');
  const sections = navLinks.map(link => $(link.hash));
  const choose = (vi, en) => root.lang === 'vi' ? vi : en;

  // A downloaded copy still links to the live chapters.
  if (location.protocol === 'file:') {
    const origin = $('link[rel="canonical"]').href;
    for (const link of all('a[href^="/doc/"]')) link.href = new URL(link.getAttribute('href'), origin);
    for (const image of all('img[src^="/doc/"]')) image.src = new URL(image.getAttribute('src'), origin);
  }

  let menuY = 0;
  function showMenu(open) {
    if (open) menuY = scrollY;
    root.classList.toggle('menu-open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.querySelector('use').setAttribute('href', open ? '#close' : '#menu');
  }
  menu.onclick = () => showMenu(!root.classList.contains('menu-open'));
  nav.addEventListener('click', event => {
    if (event.target.closest('a')) showMenu(false);
  });
  document.addEventListener('pointerdown', event => {
    if (root.classList.contains('menu-open') && !event.target.closest('.masthead')) showMenu(false);
  });
  document.querySelector('.masthead').addEventListener('click', event => {
    if (!menu.contains(event.target) && !nav.contains(event.target)) showMenu(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && root.classList.contains('menu-open')) {
      showMenu(false);
      menu.focus();
    }
  });
  document.addEventListener('focusin', event => {
    if (!event.target.closest('.masthead')) showMenu(false);
  });
  function trackSection() {
    if (root.classList.contains('menu-open') && Math.abs(scrollY - menuY) > 12) showMenu(false);
    root.classList.toggle('scrolled', scrollY > 24);
    const bottom = scrollY + innerHeight >= root.scrollHeight - 3;
    const current = bottom ? sections.at(-1) : sections.filter(el => el.getBoundingClientRect().top <= innerHeight * .32).at(-1);
    navLinks.forEach((link, i) => {
      if (sections[i] === current) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    });
  }
  addEventListener('scroll', trackSection, { passive: true });
  addEventListener('resize', trackSection);
  trackSection();

  // All chapter links in either interface lead to the Vietnamese edition.
  const translations = all('[data-en]').map(el => [el, el.textContent, el.dataset.en]);
  const labels = all('[data-label]').map(el => [el, el.getAttribute('aria-label'), el.dataset.label]);
  const train = $('[data-alt]');
  const viAlt = train.alt;
  const viTitle = document.title;
  function language(lang) {
    root.lang = lang;
    document.title = choose(viTitle, 'The Timeless Whole · William');
    translations.forEach(([el, vi, en]) => { el.textContent = choose(vi, en); });
    labels.forEach(([el, vi, en]) => el.setAttribute('aria-label', choose(vi, en)));
    train.alt = choose(viAlt, train.dataset.alt);
    $('.language-note').hidden = lang === 'vi';
    all('.languages button').forEach(button => button.setAttribute('aria-pressed', String(lang === button.lang)));
    $('#comments span').textContent = choose('Chọn chương để trao đổi', 'Choose a discussion');
  }
  function theme(light) {
    root.classList.toggle('light', light);
    $('#theme').setAttribute('aria-pressed', String(light));
  }
  all('.languages button').forEach(button => {
    button.onclick = () => {
      language(button.lang);
      try { localStorage.setItem('home-lang', button.lang); } catch {}
    };
  });
  $('#theme').onclick = () => {
    theme(!root.classList.contains('light'));
    try { localStorage.setItem('home-light', String(root.classList.contains('light'))); } catch {}
  };
  let lang = 'vi';
  try {
    if (localStorage.getItem('home-lang') === 'en') lang = 'en';
    theme(localStorage.getItem('home-light') === 'true');
  } catch {}
  language(lang);

  // Reuse the static list for chapter search, PDFs and the book's existing discussions.
  function normalize(text) {
    return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('đ', 'd').replace(/\s+/g, ' ').trim();
  }
  const results = $('.results');
  function filter() {
    const value = normalize(input.value);
    let count = 0;
    for (const row of results.children) {
      row.hidden = !row.dataset.key.includes(value);
      if (!row.hidden) count++;
    }
    $('.no-match').hidden = count !== 0;
    results.scrollTop = 0;
  }
  function find(mode) {
    const headings = {
      search: choose('Tìm chương', 'Find a chapter'),
      pdfs: choose('Bản PDF từng chương', 'Chapter PDFs'),
      comments: choose('Chọn chương để trao đổi', 'Choose a discussion')
    };
    $('#finder-title').textContent = headings[mode];
    input.placeholder = choose('Nhập số hoặc tên chương', 'Enter a chapter number or title');
    input.value = '';
    results.replaceChildren();
    for (const source of chapters) {
      const row = document.createElement('a');
      row.className = 'result';
      if (mode === 'pdfs') {
        row.href = source.dataset.pdf;
        row.target = '_blank';
        row.rel = 'noopener';
      } else {
        row.href = source.href + (mode === 'comments' ? '#binh-luan' : '');
      }
      const label = document.createElement('small');
      const title = document.createElement('span');
      label.textContent = source.querySelector('small')?.textContent || (source === chapters[0] ? choose('Đầu sách', 'Opening') : choose('Cuối sách', 'Closing'));
      title.textContent = (source.querySelector('span') || source).textContent.trim();
      row.dataset.key = normalize(label.textContent + ' ' + title.textContent);
      row.append(label, title);
      results.append(row);
    }
    filter();
    dialog.showModal();
    input.focus();
  }
  input.addEventListener('input', filter);
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) results.querySelector('a:not([hidden])')?.click();
  });
  $('#dismiss').onclick = () => dialog.close();
  dialog.addEventListener('click', event => {
    if (event.target.closest('a')) dialog.close();
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  ['search', 'comments', 'pdfs'].forEach(id => {
    const button = document.getElementById(id);
    button.setAttribute('aria-haspopup','dialog');
    button.onclick = event => {
      event.preventDefault();
      find(id);
    };
  });
  $('#pdfs').hidden = false;
  $('.tools').hidden = false;
  root.classList.add('ready');
})();
