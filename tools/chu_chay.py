"""Tính thời điểm từng chữ trên trang được đọc, để bóng chạy theo lời đọc.

Giọng máy đọc rất đều, nên mỗi tiếng được chia thời gian theo độ dài, rồi neo lại
ở từng chỗ nghỉ nghe thấy trong âm thanh ứng với dấu câu.
"""
import difflib
import re

import numpy as np

NGUYEN_AM = re.compile(r'[aeiouyàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]+')


def _khoang_lang(w, hz):
    """Đoạn tiếng nói [đầu, cuối) và các khoảng nghỉ từ 0,09 giây bên trong."""
    b = hz // 100
    n = len(w) // b
    e = np.sqrt((w[:n * b].reshape(n, b).astype(np.float64) ** 2).mean(1)) + 1e-9
    noi = e > np.percentile(e, 90) * 10 ** (-32 / 20)
    vt = np.flatnonzero(noi)
    if not len(vt):
        return 0, n / 100, []
    lang, truoc = [], vt[0]
    for v in vt[1:]:
        if v - truoc > 9:
            lang.append(((truoc + 1) / 100, v / 100))
        truoc = v
    return vt[0] / 100, (vt[-1] + 1) / 100, lang


def _neo(dau_cau, lang, tong, dai):
    """Ghép dấu câu với khoảng nghỉ theo thứ tự. Trả [(tiếng thứ, khoảng nghỉ thứ)]."""
    I, J = len(dau_cau), len(lang)
    gia = np.full((I + 1, J + 1), np.inf)
    gia[0, 0] = 0
    lui = {}
    for i in range(I + 1):
        for j in range(J + 1):
            g = gia[i, j]
            if i < I and g + .3 * dau_cau[i][1] < gia[i + 1, j]:
                gia[i + 1, j] = g + .3 * dau_cau[i][1]
                lui[i + 1, j] = (i, j, False)
            if j < J and g + .15 + lang[j][1] < gia[i, j + 1]:
                gia[i, j + 1] = g + .15 + lang[j][1]
                lui[i, j + 1] = (i, j, False)
            if i < I and j < J:
                c = g + abs(dau_cau[i][0] / tong * dai - lang[j][0]) * .5
                if c < gia[i + 1, j + 1]:
                    gia[i + 1, j + 1] = c
                    lui[i + 1, j + 1] = (i, j, True)
    ra, o = [], (I, J)
    while o != (0, 0):
        i, j, ghep = lui[o]
        if ghep:
            ra.append((i, j))
        o = (i, j)
    return ra[::-1]


def thoi_diem(tu, loi, w, hz):
    """Giây bắt đầu của từng chữ trong `tu` (None nếu không đọc). `loi`: lời đã chuẩn hóa."""
    loi = re.sub(r'</?en>', ' ', loi.lower())
    tieng, nang, dau_cau, c = [], [], [], 0.0
    for m in re.finditer(r'\w+|[.,;:!?…]', loi):
        if m.group()[0].isalnum():
            tieng.append(m.group())
            nang.append(c)
            c += max(1, len(NGUYEN_AM.findall(m.group())))
        elif c and (not dau_cau or dau_cau[-1][0] != c):
            dau_cau.append((c, 1 if m.group() in ',;:' else 2.5))
    if not tieng:
        return [None] * len(tu)
    if dau_cau and dau_cau[-1][0] == c:
        dau_cau.pop()
    dau, cuoi, lang = _khoang_lang(w, hz)
    # Vị trí khoảng nghỉ tính theo thời gian nói (bỏ các khoảng nghỉ trước đó).
    vt, nghi = [], 0.0
    for a, b in lang:
        vt.append((a - dau - nghi, b - a))
        nghi += b - a
    dai = cuoi - dau - nghi
    x, y = [0.0], [0.0]
    for i, j in _neo(dau_cau, vt, c, dai):
        if vt[j][0] > y[-1]:
            x.append(dau_cau[i][0])
            y.append(vt[j][0])
    x.append(c)
    y.append(max(dai, y[-1]))
    luc = np.interp(nang, x, y)
    giay = [dau + t + sum(d for p, d in vt if p <= t + .02) for t in luc]

    # Chữ trên trang ↔ tiếng được đọc. Số và ký hiệu đọc thành nhiều tiếng thì chia đều phần ở giữa.
    manh, chu_cua = [], []
    for k, (_, doc) in enumerate(tu):
        for t in re.findall(r'\w+', doc.lower()):
            manh.append(t)
            chu_cua.append(k)
    ra = [None] * len(tu)

    def ghi(k, t):
        if ra[k] is None or t < ra[k]:
            ra[k] = t
    for op, i, j, a, b in difflib.SequenceMatcher(None, manh, tieng, autojunk=False).get_opcodes():
        if op == 'equal':
            for p in range(j - i):
                ghi(chu_cua[i + p], giay[a + p])
        elif op == 'replace':
            for p in range(i, j):
                ghi(chu_cua[p], giay[a + (p - i) * (b - a) // (j - i)])
    # Ký hiệu đứng riêng như "=" hay "·" đi theo chữ ngay trước.
    sau = 0.0
    for k, t in enumerate(ra):
        if t is not None:
            sau = ra[k] = max(sau, t)
    return ra
