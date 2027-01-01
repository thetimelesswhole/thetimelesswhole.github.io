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
