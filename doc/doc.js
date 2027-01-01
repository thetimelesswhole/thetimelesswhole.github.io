// Cỡ chữ: nhớ lựa chọn của người đọc
const CO = ['1.125rem', '1.25rem', '1.4rem', '1rem'];
let co = 0;
try { co = +localStorage.getItem('co-chu') || 0; } catch {}
const datCo = () => document.documentElement.style.setProperty('--co', CO[co] || CO[0]);
datCo();
document.getElementById('co-chu')?.addEventListener('click', () => {
  co = (co + 1) % CO.length;
  datCo();
  try { localStorage.setItem('co-chu', co); } catch {}
});

// Nghe cả chương: phát tệp âm thanh thu sẵn, mọi máy nghe cùng một giọng.
// Các nút có sẵn trong HTML (thanh đầu trang và dưới tên chương) cùng điều khiển một bản đọc.
const nutNghe = [...document.querySelectorAll('.nghe > button')];
const nguonAm = nutNghe.find(n => n.dataset.am)?.dataset.am;
if (nguonAm) {
  const am = new Audio();
  am.preload = 'none';
  am.src = nguonAm;
  let muon = false; // người nghe đang muốn phát hay dừng
  const dau = document.querySelector('.dau');
  const the = (ten, lop, chu = '') => {
    const el = document.createElement(ten);
    el.className = lop;
    el.textContent = chu;
    if (ten === 'button') el.type = 'button';
    return el;
  };

  // Tốc độ đọc: nhớ lựa chọn, giữ nguyên cao độ giọng.
  const MUC = [.7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2];
  let toc = 1;
  try { toc = MUC.find(m => m === +localStorage.getItem('toc-do')) || 1; } catch {}
  const boToc = [];
  const datToc = () => {
    am.defaultPlaybackRate = am.playbackRate = toc;
    for (const { cham, so, nhanh } of boToc) {
      so.textContent = String(toc).replace('.', ',') + '×';
      cham.disabled = toc === MUC[0];
      nhanh.disabled = toc === MUC.at(-1);
    }
  };
  const nutToc = () => {
    const khung = the('div', 'toc-do');
    const cham = the('button', '', '−'), so = the('span', ''), nhanh = the('button', '', '+');
    khung.setAttribute('role', 'group');
    khung.setAttribute('aria-label', 'Tốc độ đọc');
    cham.setAttribute('aria-label', 'Đọc chậm lại');
    nhanh.setAttribute('aria-label', 'Đọc nhanh hơn');
    so.setAttribute('aria-live', 'polite');
    const doi = buoc => () => {
      toc = MUC[Math.min(MUC.length - 1, Math.max(0, MUC.indexOf(toc) + buoc))];
      datToc();
      try { localStorage.setItem('toc-do', toc); } catch {}
    };
    cham.onclick = doi(-1);
    nhanh.onclick = doi(1);
    khung.append(cham, so, nhanh);
    boToc.push({ cham, so, nhanh });
    return khung;
  };
  document.querySelector('.nghe-bai')?.append(nutToc());
  const hang = the('div', 'hang-doc'), veCho = the('button', 've-cho', 'Về chỗ đang đọc');
  veCho.hidden = true;
  hang.append(nutToc(), veCho);
  dau.querySelector('.nghe').after(hang);
  datToc();

  // Bóng chạy theo chữ và trang cuộn theo lời đọc. Thời điểm từng chữ nằm trong tệp .chu.json.
  let chu = null, hienTai = -1, theo = true, lanCuon = 0, lanTay = 0;
  const bongChu = window.Highlight && CSS.highlights ? new Highlight() : null;
  const bongCau = bongChu && new Highlight();
  if (bongChu) {
    CSS.highlights.set('dang-doc-cau', bongCau);
    CSS.highlights.set('dang-doc-chu', bongChu);
    bongChu.priority = 1;
  }
  let khoiCu = null;
  const napChu = async () => {
    if (chu) return;
    chu = [];
    try {
      const r = await fetch(nguonAm.replace('.m4a', '.chu.json'), { cache: 'no-cache' });
      if (!r.ok) throw new Error(r.status);
      const khoi = document.querySelector('article').querySelectorAll('h1,h2,h3,h4,p');
      for (const [so, luc] of await r.json()) {
        const el = khoi[so];
        if (!el) continue;
        // Nối các mẩu chữ của đoạn, rồi chia theo khoảng trắng đúng như lúc tính giờ.
        const mau = [];
        let day = '';
        const di = document.createTreeWalker(el, NodeFilter.SHOW_TEXT,
          n => n.parentElement.closest('button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT);
        while (di.nextNode()) { mau.push([day.length, di.currentNode]); day += di.currentNode.data; }
        const tu = [...day.matchAll(/\S+/g)];
        if (tu.length !== luc.length) { // chữ trên trang đã sửa: chỉ tô cả đoạn
          chu.push({ t: luc.find(t => t >= 0) / 100, el });
          continue;
        }
        const diem = (vt, cuoi) => {
          const m = mau.findLast(([a]) => cuoi ? a < vt : a <= vt);
          return [m[1], vt - m[0]];
        };
        let cau = { dau: 0, cuoi: 0 };
        tu.forEach((m, i) => {
          const a = m.index, b = a + m[0].length;
          if (!cau.cuoi) cau.dau = a;
          cau.cuoi = b;
          if (luc[i] >= 0) chu.push({ t: luc[i] / 100, el, a, b, cau, diem });
          if (/[.!?…][”’»")\]]*$/.test(m[0])) cau = { dau: 0, cuoi: 0 };
        });
      }
    } catch { chu = null; }
  };
  const vung = (c, a, b) => {
    const r = document.createRange();
    r.setStart(...c.diem(a, false));
    r.setEnd(...c.diem(b, true));
    return r;
  };
  const xoaBong = () => {
    bongChu?.clear();
    bongCau?.clear();
    khoiCu?.classList.remove('dang-doc-doan');
    khoiCu = null;
    hienTai = -1;
  };
  const toi = (ep = false) => {
    if (!chu?.length) return;
    // Tìm chữ cuối cùng đã bắt đầu đọc.
    const gio = am.currentTime;
    let a = 0, b = chu.length - 1;
    while (a < b) {
      const g = (a + b + 1) >> 1;
      if (chu[g].t <= gio) a = g; else b = g - 1;
    }
    const c = chu[a];
    if (a !== hienTai) {
      const cu = chu[hienTai];
      hienTai = a;
      if (c.diem && bongChu) {
        khoiCu?.classList.remove('dang-doc-doan');
        khoiCu = null;
        bongChu.clear();
        bongChu.add(vung(c, c.a, c.b));
        if (cu?.cau !== c.cau) { bongCau.clear(); bongCau.add(vung(c, c.cau.dau, c.cau.cuoi)); }
      } else if (khoiCu !== c.el) { // máy đời cũ: tô cả đoạn
        bongChu?.clear();
        bongCau?.clear();
        khoiCu?.classList.remove('dang-doc-doan');
        khoiCu = c.el;
        khoiCu.classList.add('dang-doc-doan');
      }
    }
    if (document.documentElement.classList.contains('talk-open')) return;
    const o = (c.diem ? vung(c, c.a, c.b) : c.el).getBoundingClientRect();
    const tren = dau.offsetHeight, cao = innerHeight - tren, nay = performance.now();
    const thay = o.top > tren + 8 && o.top < tren + cao * .68;
    if (!theo && thay && nay - lanTay > 1500) theo = true;
    veCho.hidden = theo;
    if (ep || (theo && !thay && nay - lanCuon > 900)) {
      lanCuon = nay;
      const em = Math.abs(o.top - tren) < innerHeight * 2 && !matchMedia('(prefers-reduced-motion: reduce)').matches;
      scrollTo({ top: scrollY + o.top - tren - cao * .22, behavior: em ? 'smooth' : 'instant' });
    }
  };
  const chay = () => { if (!am.paused) { toi(); requestAnimationFrame(chay); } };
  // Người nghe tự cuộn đi xem chỗ khác thì không kéo trang lại.
  const tuCuon = e => {
    if (am.paused || e.target.closest?.('.dau, dialog')) return;
    if (e.type === 'keydown' && (!/^(Arrow(Up|Down)|Page|Home|End| )/.test(e.key) || e.target.closest?.('button, input, textarea'))) return;
    theo = false;
    lanTay = performance.now();
  };
  for (const ten of ['wheel', 'touchmove', 'keydown']) addEventListener(ten, tuCuon, { passive: true });
  veCho.onclick = () => { theo = true; veCho.hidden = true; toi(true); };
  am.addEventListener('playing', chay);
  am.addEventListener('seeked', () => { if (dau.classList.contains('dang-nghe')) toi(); });

  const hien = (loi = '') => {
    const nhan = muon ? 'Tạm dừng' : am.currentTime > 0 && !am.ended ? 'Nghe tiếp' : 'Nghe';
    for (const n of nutNghe) {
      n.textContent = nhan;
      n.classList.toggle('dang-doc', muon);
      n.parentElement.querySelector('[role=status]').textContent = loi;
    }
  };
  const hong = () => {
    muon = false;
    hien('Chưa tải được âm thanh. Kiểm tra mạng rồi bấm Nghe lại.');
  };
  const bam = () => {
    muon = !muon;
    if (!muon) {
      am.pause();
    } else {
      theo = true;
      dau.classList.add('dang-nghe');
      napChu();
      if (am.error) { // tải lại đúng chỗ đang nghe dở
        const cho = am.currentTime;
        am.load();
        if (cho) am.addEventListener('loadedmetadata', () => { am.currentTime = cho; }, { once: true });
      }
      datToc();
      am.play().catch(e => { if (e.name !== 'AbortError') hong(); });
    }
    hien();
  };
  nutNghe.forEach(n => { n.onclick = bam; });
  // Cuộc gọi đến, rút tai nghe hoặc bấm trên màn hình khóa cũng đổi trạng thái nút.
  am.onplay = () => { muon = true; hien(); };
  am.onpause = () => { muon = false; hien(); };
  am.onended = () => { muon = false; am.currentTime = 0; hien(); xoaBong(); veCho.hidden = true; dau.classList.remove('dang-nghe'); };
  am.onerror = hong;
  if (navigator.mediaSession && window.MediaMetadata) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: document.querySelector('.ten h1')?.textContent || document.title,
      artist: document.querySelector('.ten .chuong')?.textContent || 'William',
      album: 'Học thuyết Cái toàn thể phi thời gian',
    });
  }
}
new ResizeObserver(([d]) => {
  document.documentElement.style.setProperty('--cao-dau', d.target.offsetHeight + 'px');
}).observe(document.querySelector('.dau'));

// Bình luận: đọc từ GitHub Issues, chỉ hiển thị dạng chữ thuần
const khung = document.getElementById('binh-luan');
if (khung?.dataset.issue) {
  const ds = khung.querySelector('.ds');
  const xem = new IntersectionObserver(async ([v]) => {
    if (!v.isIntersecting) return;
    xem.disconnect();
    ds.textContent = 'Đang tải bình luận…';
    try {
      const r = await fetch(`https://api.github.com/repos/${khung.dataset.repo}/issues/${khung.dataset.issue}/comments?per_page=100`,
        { headers: { Accept: 'application/vnd.github.text+json' } });
      if (!r.ok) throw new Error(r.status);
      const bl = await r.json();
      ds.textContent = bl.length ? '' : 'Chưa có bình luận nào. Mời bạn viết bình luận đầu tiên.';
      for (const b of bl) {
        const d = document.createElement('div'), a = document.createElement('div'), p = document.createElement('p');
        d.className = 'bl'; a.className = 'ai';
        a.textContent = `${b.user?.login ?? 'Ẩn danh'} · ${new Date(b.created_at).toLocaleDateString('vi-VN')}`;
        p.textContent = b.body_text ?? '';
        d.append(a, p); ds.append(d);
      }
    } catch {
      ds.textContent = 'Chưa tải được bình luận. Bạn vẫn có thể xem và viết bình luận trên GitHub bằng nút dưới đây.';
    }
  }, { rootMargin: '300px' });
  xem.observe(khung);
}
