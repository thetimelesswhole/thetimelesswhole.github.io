# Dựng trang đọc từ bản thảo PDF

Các trang trong `doc/` được tạo tự động, lời văn lấy nguyên từ PDF. Khi bản thảo đổi, tải PDF mới rồi chạy lại, không sửa tay từng trang.

1. Đặt PDF vào một thư mục, đặt tên theo chương: `mo-dau.pdf`, `01.pdf`, `09a.pdf`, `16b.pdf`, `ket-luan.pdf`.
2. `pip install pymupdf pillow`
3. `python3 tools/trich_pdf.py THU_MUC_PDF THU_MUC_TAM`
4. `python3 tools/dung_trang.py THU_MUC_TAM .`

Giao diện sửa ở `doc/doc.css` và `doc/doc.js`. Tên chương, mã tệp Drive và số bản khai ở đầu `tools/dung_trang.py`.
Mô tả hình cho người khiếm thị ở `tools/mo_ta_hinh.json`.

Bình luận dùng GitHub Issues. `doc/binh-luan.json` ghép mã chương với số issue, ví dụ `{"01": 5}`. Chương chưa có số thì nút bình luận mở một issue mới.
