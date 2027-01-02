---
permalink: /doc/doc.js
---
{% capture doc_js %}{% include_relative doc/doc.js %}{% endcapture -%}
{{ doc_js | split: '// Bình luận:' | first }}
let discussion = document.getElementById('binh-luan');
if (!discussion && document.querySelector('main .ml')) {
  // The table of contents shares the general discussion on the homepage.
  discussion = document.createElement('section');
  discussion.id = 'binh-luan';
  discussion.className = 'binh-luan';
  discussion.dataset.index = '';
  const heading = document.createElement('h2');
  heading.textContent = 'Bình luận về học thuyết';
  discussion.append(heading);
  document.querySelector('main').append(discussion);
}
if (discussion) {
  const status = document.createElement('p');
  status.textContent = 'Đang mở phần bình luận…';
  discussion.replaceChildren(discussion.querySelector('h2'), status);
  import('/assets/binh-luan.js?v=5').catch(() => {
    status.textContent = 'Chưa mở được phần bình luận. Vui lòng tải lại trang.';
  });
}
