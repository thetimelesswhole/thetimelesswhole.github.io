// The inline thread and the panel share a single form, draft and list.
const bubble = `<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none"
  stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
  <path d="M21.5 11.25c0 5.1-4.1 9-9.5 9-1.6 0-3.1-.3-4.4-.9L2 21l1.7-5.1a8.5 8.5 0 0 1-1.2-4.65c0-5.05 4.2-9 9.5-9s9.5 3.95 9.5 9Z"/>
  <path d="M8 9.5h8M8 13.5h5"/></svg>`;

export function addPanel({root,box,headings,tr,shown,onOpen,onClose}) {
  const launcher = document.createElement('button');
  launcher.type = 'button';
  launcher.className = 'talk-launch';
  launcher.innerHTML = bubble + '<span></span>';
  const panel = document.createElement('dialog');
  panel.className = 'talk-panel';
  panel.id = 'talk-panel';
  panel.setAttribute('aria-labelledby','talk-title');
  panel.innerHTML = `
    <header>
      <h2 id="talk-title"></h2>
      <button type="button" autofocus>
        <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
          <path d="M6 6l12 12M6 18 18 6"/>
        </svg>
      </button>
    </header>
    <div class="talk-scroll"></div>`;
  const close = panel.querySelector('button');
  const scroller = panel.querySelector('.talk-scroll');
  const title = () => shown(document.querySelector('.ten .chuong')) || shown(document.querySelector('article h1'));
  const viewport = window.visualViewport;
  const modal = typeof panel.showModal === 'function';
  let source, savedY;
  const actions = document.querySelector('.dau nav');
  if (actions) actions.before(launcher);
  else document.body.append(launcher);
  if (modal) document.body.append(panel);

  function labels() {
    launcher.querySelector('span').textContent = tr('Bình luận','Comment');
    panel.querySelector('h2').textContent = title() ? tr('Bình luận · ','Comments · ') + title() :
      tr('Bình luận về học thuyết','Discuss the theory');
    close.setAttribute('aria-label',tr('Đóng bình luận','Close comments'));
  }
  labels();

  // Keep the editor and the close button above the on-screen keyboard.
  function fit() {
    if (!viewport || !panel.open) return;
    panel.style.setProperty('--visible-height', viewport.height + 'px');
    panel.style.setProperty('--keyboard', Math.max(0,innerHeight - viewport.height - viewport.offsetTop) + 'px');
  }
  function finish() {
    if (box.parentElement !== scroller) return;
    viewport?.removeEventListener('resize', fit);
    viewport?.removeEventListener('scroll', fit);
    root.append(box);
    root.style.removeProperty('min-height');
    document.documentElement.classList.remove('talk-open');
    onClose();
    source?.focus({preventScroll:true});
    if (Math.abs(scrollY - savedY) > 1) window.scrollTo({top:savedY,behavior:'instant'});
  }
  function dismiss() {
    if (!panel.open) return;
    panel.close();
    finish();
  }
  close.onclick = dismiss;
  panel.addEventListener('cancel',event => { event.preventDefault(); dismiss(); });
  panel.addEventListener('close',() => { if (!panel.open) finish(); });
  panel.addEventListener('click',event => {
    if (event.target !== panel) return;
    const r = panel.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dismiss();
  });

  function open(button, section) {
    if (panel.open) return;
    source = button;
    savedY = scrollY;
    if (!modal) {
      onOpen(section);
      root.scrollIntoView({block:'start'});
      return;
    }
    // Reserve the space left by the inline thread to avoid moving the reader.
    root.style.minHeight = root.getBoundingClientRect().height + 'px';
    scroller.append(box);
    document.documentElement.classList.add('talk-open');
    panel.showModal();
    fit();
    viewport?.addEventListener('resize', fit);
    viewport?.addEventListener('scroll', fit);
    scroller.scrollTop = 0;
    onOpen(section);
  }
  function trigger(button, section) {
    if (modal) {
      button.setAttribute('aria-haspopup','dialog');
      button.setAttribute('aria-controls',panel.id);
    }
    button.onclick = () => open(button,section);
  }
  trigger(launcher);
  for (const [id,section] of headings) {
    const {element,label} = section;
    const point = document.createElement('button');
    point.className = 'talk-point';
    point.type = 'button';
    point.innerHTML = bubble;
    point.title = 'Bình luận về ý này';
    point.setAttribute('aria-label','Bình luận về ' + label);
    trigger(point,id);
    element.classList.add('talk-heading');
    if (!element.hasAttribute('aria-label')) element.setAttribute('aria-label',label);
    element.append(point);
  }
  if (!actions && 'IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      if (!panel.open) launcher.hidden = entry.isIntersecting;
    }).observe(box.querySelector('.talk-editor'));
  }
  return {labels,dismiss,top() {
    if (panel.open) scroller.scrollTop = 0;
    else box.scrollIntoView({block:'start'});
  }};
}
