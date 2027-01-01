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
const nutNghe = [...document.querySelectorAll('.nghe button')];
const nguonAm = nutNghe.find(n => n.dataset.am)?.dataset.am;
if (nguonAm) {
  const am = new Audio();
  am.preload = 'none';
  am.src = nguonAm;
  let muon = false; // người nghe đang muốn phát hay dừng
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
      if (am.error) { // tải lại đúng chỗ đang nghe dở
        const cho = am.currentTime;
        am.load();
        if (cho) am.addEventListener('loadedmetadata', () => { am.currentTime = cho; }, { once: true });
      }
      am.play().catch(e => { if (e.name !== 'AbortError') hong(); });
    }
    hien();
  };
  nutNghe.forEach(n => { n.onclick = bam; });
  // Cuộc gọi đến, rút tai nghe hoặc bấm trên màn hình khóa cũng đổi trạng thái nút.
  am.onplay = () => { muon = true; hien(); };
  am.onpause = () => { muon = false; hien(); };
  am.onended = () => { muon = false; am.currentTime = 0; hien(); };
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
