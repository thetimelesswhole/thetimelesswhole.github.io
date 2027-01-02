# Dựng trang đọc từ bản thảo PDF

Các trang trong `doc/` được tạo tự động, lời văn lấy nguyên từ PDF. Khi bản thảo đổi, tải PDF mới rồi chạy lại, không sửa tay từng trang.

1. Đặt PDF vào một thư mục, đặt tên theo chương: `mo-dau.pdf`, `01.pdf`, `09a.pdf`, `16b.pdf`, `ket-luan.pdf`.
2. `pip install pymupdf pillow`
3. `python3 tools/trich_pdf.py THU_MUC_PDF THU_MUC_TAM`
4. `python3 tools/dung_trang.py THU_MUC_TAM .`

Giao diện sửa ở `doc/doc.css` và `doc/doc.js`. Tên chương, mã tệp Drive và số bản khai ở đầu `tools/dung_trang.py`.
Mô tả hình cho người khiếm thị ở `tools/mo_ta_hinh.json`.

Bình luận dùng GitHub Issues. `doc/binh-luan.json` ghép mã chương với số issue, ví dụ `{"01": 5}`. Chương chưa có số thì nút bình luận mở một issue mới.

**Lưu ý:** từ 01.01.2027 các tệp `doc/*.html` được sửa trực tiếp (Bản web chỉnh lý). Chạy lại `tools/dung_trang.py` sẽ ghi đè các chỉnh sửa đó bằng lời văn trong PDF, nên không chạy lại vào thư mục này.

## Nút Nghe

Mỗi bài có một tệp `doc/am-thanh/<bài>.m4a` thu sẵn bằng [VieNeu-TTS v3 Turbo](https://github.com/pnnbao97/VieNeu-TTS) (Apache 2.0, chạy tại chỗ, không tốn phí), giọng Mai Anh. Tệp `.json` cùng tên ghi vị trí từng đoạn.

**Sau khi sửa chữ trong `doc/*.html`**, chạy `python tools/tao_am_thanh.py`. Chỉ đoạn đổi chữ được đọc lại. Muốn biết bài nào đang lệch với âm thanh: `python tools/tao_am_thanh.py --kiem-tra`.

Tệp `.chu.json` ghi thời điểm từng chữ để bóng chạy theo lời đọc; lệnh trên tự tính lại.

Cách đọc ký hiệu, công thức, tên viết tắt sửa ở `tools/loi_doc.py`. Đổi giọng: đặt biến môi trường `GIONG`.

## Tiếng Anh và Song ngữ

`tools/song_ngu.py` ghép bản dịch vào một chương và đổi trang sang giao diện Tiếng Việt / English / Song ngữ (`doc/song-ngu.js`, `doc/song-ngu.css`). Cách dùng ở đầu tệp. Sau khi ghép, chữ tiếng Anh sửa thẳng trong `doc/*.html`, ở các thẻ `class="en"`.

**Sau khi sửa chữ tiếng Anh**, chạy `python tools/tieng_anh.py`: giọng [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0, chạy tại chỗ, không tốn phí), giọng `bm_george`. Xem trang nào lệch: `--kiem-tra`. Lời mở đầu có trang và tệp âm thanh riêng (`mo-dau-en.mp3`), hai công cụ này không đụng tới.

## Toàn văn cho Google và AI

`toan-van.html`, `toan-van.txt`, `full-text.html`, `full-text.txt` và `/en/*.html` được GitHub Pages (Jekyll) tự dựng từ `doc/*.html` mỗi lần đẩy lên main. Sửa chữ trong `doc/*.html` như thường, đừng sửa chữ ở các tệp này.

- Cách tách tiếng Việt, tiếng Anh: `_includes/mot-tieng.html`, dựa vào thẻ `class="vi"` và `class="en"`.
- Thêm một chương mới thì toàn văn tự có; cần thêm `doc/<bài>-en.htm`, dòng trong `doc/index-en.htm`, `llms.txt`, `sitemap.xml`.
- Chữ trong `doc/` không được chứa hai dấu ngoặc nhọn liền nhau hoặc dấu ngoặc nhọn kèm `%`, vì Jekyll sẽ hiểu là lệnh.
