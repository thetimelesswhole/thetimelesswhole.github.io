---
permalink: /doc/doc.js
---
{% capture doc_js %}{% include_relative doc/doc.js %}{% endcapture -%}
{{ doc_js | split: '// Bình luận:' | first }}
const discussion = document.getElementById('binh-luan');
if (discussion) {
  const status = document.createElement('p');
  status.textContent = 'Đang mở phần bình luận…';
  discussion.replaceChildren(discussion.querySelector('h2'), status);
  import('/assets/binh-luan.js').catch(() => {
    status.textContent = 'Chưa mở được phần bình luận. Vui lòng tải lại trang.';
  });
}
