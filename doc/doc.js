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

// Nghe nội dung bài viết. Dùng chung cho bản tĩnh và bản do Jekyll dựng.
function themNutNghe(bai) {
  const tieuDe = bai.querySelector('.ten');
  const dau = document.querySelector('.dau');
  if (!tieuDe || !dau) return;

  // Nút có sẵn trong HTML. Bổ sung nếu trình duyệt còn giữ trang cũ.
  let thanh = dau.querySelector('.nghe');
  if (!thanh) {
    thanh = document.createElement('div');
    thanh.className = 'nghe';
    const phat = document.createElement('button');
    phat.type = 'button';
    phat.textContent = 'Nghe';
    const trangThai = document.createElement('span');
    trangThai.setAttribute('role', 'status');
    thanh.append(phat, trangThai);
    dau.classList.add('co-nghe');
    dau.insertBefore(thanh, dau.querySelector('nav'));
  }
  const nut = thanh.querySelector('button');
  const bao = thanh.querySelector('span');
  // Khi nhảy đến một mục, chừa đủ chỗ cho cả thanh điều hướng.
  if (window.ResizeObserver) {
    new ResizeObserver(() => {
      document.documentElement.style.setProperty('--cao-dau', dau.offsetHeight + 'px');
    }).observe(dau);
  }

  const may = window.SpeechSynthesisUtterance && window.speechSynthesis;
  const AmThanh = window.AudioContext || window.webkitAudioContext;
  let am, dongGiong;
  function dsGiongDoc() {
    try { return may ? may.getVoices() : []; } catch { return []; }
  }
  dsGiongDoc(); // Một số trình duyệt cần thời gian nạp danh sách giọng.
  let giong, cau, luot, hen;
  let viTri = 0, tu = 0;
  let dangDoc = false;

  function noiDung() {
    const ds = [tieuDe.querySelector('h1').textContent.trim()];
    const khoi = bai.querySelectorAll(':scope > h2, :scope > h3, :scope > h4, :scope > p, :scope > blockquote p');
    for (const el of khoi) {
      if (el.matches('.video, .tl, [hidden]')) continue;
      if (el.matches('.nhan-dong, .phu') && el.querySelector('a')) continue;
      if (/^(TƯ LIỆU \/|TÀI LIỆU ĐỐI CHIẾU)/.test(el.querySelector('.nhan')?.textContent)) break;
      const ban = el.cloneNode(true);
      ban.querySelectorAll('sup, .so, .nhan, [aria-hidden="true"]').forEach(n => n.remove());
      // Bỏ nguồn đặt trong ngoặc, giữ nguyên những câu văn có gắn liên kết.
      ban.querySelectorAll('a[href]').forEach(a => {
        if (/[;(]\s*$/.test(a.previousSibling?.textContent || '')) a.remove();
      });
      const text = ban.textContent
        .replace(/\s*\([;\s]*\)/g, '')
        .replace(/([.!?])\.(?= |$)/g, '$1')
        .replace(/\s*\[\d+[a-z]?(?:[, –-]+\d+[a-z]?)*\]/gi, '')
        .replace(/\s*\((?:KGR|TGR|KTGR)\)/g, '')
        .replace(/\bKTGR\b/g, 'Không Thời Gian Riêng')
        .replace(/\bKGR\b/g, 'Không Gian Riêng')
        .replace(/\bTGR\b/g, 'Thời Gian Riêng')
        .replace(/\s+/g, ' ').trim();

      // Chia ở cuối câu hoặc giữa hai cụm từ để máy không ngắt bài dài.
      const viTriDauDoan = ds.length;
      for (let dong of text.replace(/([.!?…][”’»"]?) /g, '$1\n').split('\n')) {
        while (dong.length > 140) {
          const den = Math.min(140, dong.length - 25);
          const dauNgat = Math.max(dong.lastIndexOf(', ', den - 1), dong.lastIndexOf('; ', den - 1));
          const cat = dauNgat >= 60 ? dauNgat + 1 : dong.lastIndexOf(' ', den);
          if (cat < 1) break;
          ds.push(dong.slice(0, cat));
          dong = dong.slice(cat).trimStart();
        }
        if (!dong) continue;
        const truoc = ds[ds.length - 1];
        if (ds.length > viTriDauDoan && truoc.length + dong.length < 140) {
          ds[ds.length - 1] = truoc + ' ' + dong;
        } else {
          ds.push(dong);
        }
      }
    }
    return ds;
  }

  function hien(nhan, loi = '') {
    nut.textContent = nhan;
    nut.classList.toggle('dang-doc', dangDoc);
    bao.textContent = loi;
  }

  function ngatMay() {
    clearTimeout(hen);
    if (luot) {
      luot = null; // Bỏ qua sự kiện cũ sau khi ngắt.
      may.cancel();
    }
  }

  function dung() {
    dangDoc = false;
    ngatMay();
    dongGiong?.();
    dongGiong = null;
    if (am) {
      am.close().catch(() => {});
      am = null;
    }
  }

  function ketThuc() {
    dung();
    viTri = tu = 0;
    hien('Nghe');
  }

  function baoLoi() {
    dung();
    hien('Nghe', 'Chưa phát được. Hãy bấm Nghe để thử lại.');
  }

  function dieuKhienAm(phat) {
    const hienTai = am;
    (phat ? am.resume() : am.suspend()).catch(() => {
      if (hienTai === am) baoLoi();
    });
  }

  // Giữ nguyên vị trí và nút điều khiển nếu cần chuyển giọng giữa bài.
  async function doiGiong() {
    ngatMay();
    if (!AmThanh || !window.Worker) {
      dung();
      hien('Nghe', 'Thiết bị chưa hỗ trợ đọc tiếng Việt.');
      return;
    }
    let hienTai;
    try {
      hienTai = am = new AmThanh();
      dieuKhienAm(true);
      hien('Tạm dừng', 'Đang tải giọng đọc…');
      const {docDuPhong} = await import('./giong.js');
      if (am !== hienTai) return;
      dongGiong = docDuPhong(am,
        () => cau[viTri]?.slice(tu),
        () => { bao.textContent = ''; },
        () => {
          tu = 0;
          if (++viTri === cau.length) ketThuc();
        },
        () => { if (am === hienTai) baoLoi(); });
    } catch {
      if (!hienTai || am === hienTai) baoLoi();
    }
  }

  function canhGio(ms = 30000) {
    clearTimeout(hen);
    hen = setTimeout(doiGiong, ms);
  }

  function docCau() {
    if (viTri >= cau.length) return ketThuc();
    const batDau = tu;
    const u = new SpeechSynthesisUtterance(cau[viTri].slice(batDau));
    luot = u;
    u.lang = 'vi-VN';
    if (giong) u.voice = giong;
    u.onstart = () => { if (luot === u && dangDoc) canhGio(); };
    u.onboundary = e => {
      if (luot === u && e.name === 'word' && e.charIndex < u.text.length) {
        tu = batDau + e.charIndex;
      }
    };
    u.onend = () => {
      if (luot !== u) return;
      clearTimeout(hen);
      luot = null;
      if (!dangDoc) return;
      viTri++;
      tu = 0;
      docCau();
    };
    u.onerror = e => {
      if (luot !== u) return;
      if (!dangDoc) { luot = null; return; }
      if (e.error === 'interrupted' || e.error === 'canceled') {
        dung();
        hien('Nghe tiếp');
      } else {
        doiGiong();
      }
    };
    canhGio(10000);
    try { may.speak(u); } catch { doiGiong(); }
  }

  nut.onclick = () => {
    if (am) {
      dangDoc = !dangDoc;
      dieuKhienAm(dangDoc);
      hien(dangDoc ? 'Tạm dừng' : 'Nghe tiếp');
      return;
    }
    if (dangDoc) {
      dangDoc = false;
      clearTimeout(hen);
      try { may.pause(); } catch { dung(); }
      hien('Nghe tiếp');
      return;
    }

    const dsGiong = dsGiongDoc();
    const tiengViet = dsGiong.filter(v => /^vi(?:[-_]|$)/i.test(v.lang));
    giong = tiengViet.find(v => v.localService) || tiengViet[0];
    if (!cau) cau = noiDung();
    dangDoc = true;
    if (!may || (!giong && dsGiong.length && !luot)) return doiGiong();
    hien('Tạm dừng');
    if (luot && may.paused && may.speaking) {
      canhGio();
      try { may.resume(); return; } catch { clearTimeout(hen); }
    }
    // Một số điện thoại dừng hẳn khi bấm tạm dừng. Đọc lại từ vị trí gần nhất.
    if (luot) { luot = null; may.cancel(); }
    if (may.paused) {
      try { may.resume(); } catch { return doiGiong(); }
    }
    docCau();
  };

  window.addEventListener('pagehide', ketThuc);
}
const baiDoc = document.querySelector('#noi-dung article');
if (baiDoc) themNutNghe(baiDoc);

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
