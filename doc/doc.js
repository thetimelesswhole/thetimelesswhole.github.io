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
if (khung) {
  const ds = khung.querySelector('.ds'), so = khung.dataset.issue;
  const tr = (vi, en) => document.documentElement.lang === 'en' ? en : vi;
  let bl = null, tinh = '';
  const ve = () => {
    ds.textContent = tinh === 'tai' ? tr('Đang tải bình luận…', 'Loading comments…')
      : tinh === 'loi' ? tr('Chưa tải được bình luận. Bạn vẫn có thể xem và viết bình luận trên GitHub bằng nút dưới đây.',
        'Could not load comments. You can still read and post them on GitHub with the button below.')
      : bl && !bl.length ? tr('Chưa có bình luận nào. Mời bạn viết bình luận đầu tiên.', 'No comments yet. Be the first to comment.') : '';
    if (tinh) return;
    for (const b of bl ?? []) {
      const d = document.createElement('div'), a = document.createElement('div'), p = document.createElement('p');
      d.className = 'bl'; a.className = 'ai';
      a.textContent = `${b.user?.login ?? tr('Ẩn danh', 'Anonymous')} · ${new Date(b.created_at).toLocaleDateString(tr('vi-VN', 'en-GB'))}`;
      p.textContent = b.body_text ?? '';
      d.append(a, p); ds.append(d);
    }
  };
  const tai = async () => {
    tinh = 'tai'; ve();
    try {
      const r = await fetch(`https://api.github.com/repos/${khung.dataset.repo}/issues/${so}/comments?per_page=100`,
        { headers: { Accept: 'application/vnd.github.text+json' } });
      if (!r.ok) throw new Error(r.status);
      bl = await r.json(); tinh = '';
    } catch { tinh = 'loi'; }
    ve();
  };
  if (so) {
    const xem = new IntersectionObserver(([v]) => { if (v.isIntersecting) { xem.disconnect(); tai(); } }, { rootMargin: '300px' });
    xem.observe(khung);
    new MutationObserver(ve).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  }
  // Lối tắt xuống phần bình luận ở đầu trang đọc
  const nav = document.querySelector('.dau nav');
  if (nav) {
    const a = document.createElement('a');
    a.href = '#binh-luan'; a.textContent = 'Bình luận';
    nav.prepend(a);
  }
}
