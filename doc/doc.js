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
  if (!tieuDe || bai.querySelector('.nghe')) return;

  const thanh = document.createElement('div');
  thanh.className = 'nghe';
  const nut = document.createElement('button');
  nut.type = 'button';
  nut.textContent = 'Nghe';
  const bao = document.createElement('span');
  bao.setAttribute('role', 'status');
  thanh.append(nut, bao);
  tieuDe.after(thanh);

  // Giữ chính nút này dưới thanh điều hướng khi người nghe cuộn trang.
  const dau = document.querySelector('.dau');
  if (dau && window.ResizeObserver) {
    new ResizeObserver(() => {
      thanh.style.top = dau.offsetHeight + 'px';
    }).observe(dau);
  }

  const may = window.speechSynthesis;
  if (!may || !window.SpeechSynthesisUtterance) {
    nut.onclick = () => { bao.textContent = 'Trình duyệt này chưa hỗ trợ đọc thành tiếng.'; };
    return;
  }
  function dsGiongDoc() {
    try { return may.getVoices(); } catch { return []; }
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
    thanh.classList.toggle('giu', nhan !== 'Nghe');
    bao.textContent = loi;
  }

  function dung() {
    clearTimeout(hen);
    dangDoc = false;
    if (luot) {
      luot = null; // Bỏ qua sự kiện cũ do cancel() gửi tới sau khi nghe tiếp.
      may.cancel();
    }
  }

  function baoLoi(loi) {
    dung();
    const thieu = loi === 'voice-unavailable' || loi === 'language-unavailable';
    hien('Nghe', thieu ? 'Thiết bị chưa có giọng đọc tiếng Việt.' : 'Chưa phát được. Hãy bấm Nghe để thử lại.');
  }

  function canhGio(ms = 30000) {
    clearTimeout(hen);
    hen = setTimeout(() => baoLoi('timeout'), ms);
  }

  function docCau() {
    if (viTri >= cau.length) {
      viTri = tu = 0;
      dangDoc = false;
      hien('Nghe');
      return;
    }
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
      baoLoi(e.error);
    };
    canhGio(10000);
    try { may.speak(u); } catch { baoLoi(); }
  }

  nut.onclick = () => {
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
    // Danh sách có thể chưa tải xong. Khi trống, để máy chọn theo vi-VN.
    if (!giong && dsGiong.length && !luot) return baoLoi('language-unavailable');
    if (!cau) cau = noiDung();
    dangDoc = true;
    hien('Tạm dừng');
    if (luot && may.paused && may.speaking) {
      canhGio();
      try { may.resume(); return; } catch { clearTimeout(hen); }
    }
    // Một số điện thoại dừng hẳn khi bấm tạm dừng. Đọc lại từ vị trí gần nhất.
    if (luot) { luot = null; may.cancel(); }
    if (may.paused) {
      try { may.resume(); } catch { return baoLoi(); }
    }
    docCau();
  };

  window.addEventListener('pagehide', () => {
    dung();
    viTri = tu = 0;
    hien('Nghe');
  });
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
