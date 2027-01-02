"""Ghép bản dịch tiếng Anh vào một trang chương, đổi trang sang giao diện Tiếng Việt / English / Song ngữ.

    python tools/song_ngu.py chuong-02 --liet-ke > ban-dich.txt   # mỗi câu tiếng Việt một dòng
    # dịch từng dòng tại chỗ, giữ nguyên số dòng
    python tools/song_ngu.py chuong-02 ban-dich.txt

Trong bản dịch: ^3 là chú thích số 3, {chữ} là liên kết có trong câu gốc, thẻ HTML như <strong> viết thẳng.
Lời tiếng Việt giữ nguyên từng chữ. Chạy xong thì tạo giọng đọc bằng tools/tieng_anh.py.
"""
import html, re, sys
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / 'doc'
TEN = {
    'mo-dau': ('Preface', 'The Timeless Whole'),
    'chuong-01': ('Chapter 1', 'From the Human Body to the Universe'),
    'chuong-02': ('Chapter 2', 'The Relativity of the Individual'),
    'chuong-03': ('Chapter 3', 'The Oneness of the Whole'),
    'chuong-04': ('Chapter 4', 'The Place of Time in the Whole'),
    'chuong-05': ('Chapter 5', 'No Beginning, No End'),
    'chuong-06': ('Chapter 6', 'Arising, Passing Away, and Transformation in the Whole'),
    'chuong-07': ('Chapter 7', 'The Individual Space of a Particle of Matter'),
    'chuong-08': ('Chapter 8', 'When Individual Spaces Interweave'),
    'chuong-09': ('Chapter 9', 'From Interweaving to an Account of the Forces'),
    'chuong-09a': ('Chapter 9A', 'A Tunnel Through the Centre of the Earth'),
    'chuong-10': ('Chapter 10', 'From Individual Space to Individual Time'),
    'chuong-11': ('Chapter 11', 'Clocks, Events, and the Observer'),
    'chuong-12': ('Chapter 12', 'The Dilation of Time'),
    'chuong-13': ('Chapter 13', 'Thời Khi and the Relationships Among Individual Times'),
    'chuong-14': ('Chapter 14', 'Gút Võng and the Constraints on the Individual'),
    'chuong-15': ('Chapter 15', 'The History of the Universe Within the Timeless Whole'),
    'chuong-16': ('Chapter 16', 'Life and the Possible Emergence of Consciousness'),
    'chuong-16a': ('Chapter 16A', 'DNA and the Traces of Information'),
    'chuong-16b': ('Chapter 16B', 'The Nature of Information'),
    'chuong-17': ('Chapter 17', 'Intuition, Omens, and Premonition'),
    'chuong-18': ('Chapter 18', 'Pointing Directly to the Mind, Seeing One’s Nature, Becoming Buddha'),
    'chuong-19': ('Chapter 19', 'The Limits of Language and Thought'),
    'ket-luan': ('End of the book', 'Conclusion and Appendices'),
}
CAT = re.compile(r'(?<=[.!?…])((?:[”"’)]|</(?:em|strong|i|b)>|<sup>.*?</sup>)*)\s+'
                 r'(?=(?:<(?:em|strong|i|b|a)\b[^>]*>)*[“"(]*[A-ZÀ-ỸĐ])')
KHOI = re.compile(r'<(h[1-4]|p|li|td|th)\b([^>]*)>(.*?)</\1>', re.S)
VE = re.compile(r'\s*<a class="ve".*?</a>\s*$', re.S)


TEN_TAT = ('F. Engel', 'G. M. Conley', 'A. N. Prior', 'A. Klotz', 'E. L. Hahn')   # dấu chấm trong tên người không kết thúc câu


NGUYEN = re.compile(r'class="(?:tl|phu|kinh-ten|nhan-dong)"')   # dòng tài liệu tham khảo: cả đoạn là một câu


def cau(the, ruot, tt=''):
    if NGUYEN.search(tt):
        return [ruot]
    ruot = re.sub(r'(<strong>\d+\.) ', r'\1\0', ruot)
    for t in TEN_TAT:
        ruot = ruot.replace(t, t.replace(' ', '\0'))
    return khep([c.replace('\0', ' ') for c in tach(the, ruot)], 'a')


def khep(ds, loai='strong|em'):
    """Thẻ <strong>, <em>, <a> trải qua nhiều câu thì đóng ở cuối câu này, mở lại ở đầu câu sau."""
    ra, mo = [], []
    for c in ds:
        dau = ''.join(mo)
        for the in re.findall(rf'</?(?:{loai})\b[^>]*>', c):
            mo.pop() if the[1] == '/' else mo.append(the)
        ra.append(dau + c + ''.join(re.sub(r'<(\w+).*', r'</\1>', t) for t in reversed(mo)))
    return ra


def tach(the, ruot):
    if the in ('li', 'td', 'th') or 'class="ve"' in ruot:
        return [VE.sub('', ruot)]
    ra, dau = [], 0
    for m in CAT.finditer(ruot):
        ra.append(ruot[dau:m.end(1)])
        dau = m.end()
    return ra + [ruot[dau:]]


def co_chu(s):
    return re.search(r'[^\W\d_]', re.sub(r'<[^>]+>', '', s))


def sang_anh(viet, anh):
    """Đặt lại số mục, chú thích và liên kết của câu Việt vào câu Anh."""
    anh = re.sub(r'&(?!\w+;|#)', '&amp;', anh)
    sup = {m[1]: m[0] for m in re.finditer(r'<sup><a href="#ct-(\w+)".*?</sup>', viet)}
    dung = re.findall(r'\^(\w+)', anh)
    if sorted(dung) != sorted(sup):
        sys.exit(f'Chú thích không khớp: {viet[:80]} / {anh[:80]}')
    anh = re.sub(r'\^(\w+)', lambda m: re.sub(r'id="([^"]+)"', r'id="\1-en"', sup[m[1]]), anh)
    lk = [m[0] for m in re.finditer(r'<a\b[^>]*>', re.sub(r'<sup>.*?</sup>', '', viet))]
    if re.fullmatch(r'<a\b[^>]*>(?:(?!</a>).)*</a>', viet.strip(), re.S):
        anh = f'{lk[0]}{anh.strip("{}")}</a>'
    elif anh.count('{') != len(lk):
        sys.exit(f'Liên kết không khớp: {viet[:80]} / {anh[:80]}')
    else:
        for mo in lk:
            anh = anh.replace('{', mo, 1).replace('}', '</a>', 1)
    so = re.match(r'<span class="so">.*?</span>\s*', viet)
    return (so[0] if so else '') + anh


def bai_cua(s):
    a, b = s.index('<article'), s.index('</article>')
    a = s.index('>', a) + 1
    bai = re.sub(r'<div class="nghe nghe-bai">.*?</div>\n?', '', s[a:b], flags=re.S)
    return re.sub(r'<details class="muc">.*?</details>\n?', '', bai, flags=re.S).strip()


def liet_ke(bai):
    for m in KHOI.finditer(bai):
        for c in cau(m[1], m[3], m[2]):
            if co_chu(c):
                c = re.sub(r'<span class="so">.*?</span>\s*', '', c)
                c = re.sub(r'<sup><a href="#ct-(\w+)".*?</sup>', r'^\1', c)
                c = re.sub(r'<a\b[^>]*>(.*?)</a>', r'{\1}', c)
                yield re.sub(r'\s+', ' ', html.unescape(c)).strip()


THANG = 'January February March April May June July August September October November December'.split()


def o_so(m):
    """Ô bảng chỉ có số: đổi dấu thập phân và ngày tháng sang cách viết tiếng Anh."""
    the, tt, ruot = m.groups()
    if co_chu(ruot) or 'class="vi"' in ruot:
        return m[0]
    anh = re.sub(r'\b(\d\d)\.(\d\d)\.(\d{4})\b', lambda n: f'{int(n[1])} {THANG[int(n[2]) - 1]} {n[3]}', ruot)
    if anh == ruot:
        anh = re.sub(r'\d[\d.,]*\d', lambda n: n[0].translate(str.maketrans('.,', ',.')), ruot)
    return m[0] if anh == ruot else f'<{the}{tt}><span class="cau chi-so"><span class="vi">{ruot}</span><span class="en" lang="en">{anh}</span></span></{the}>'


def doi_so(bai):
    return re.sub(r'<(td|th)\b([^>]*)>(.*?)</\1>', o_so, bai, flags=re.S)


def ghep(bai, dong):
    dong = iter(dong)

    def mot(m):
        the, tt, ruot = m.groups()
        ve = VE.search(ruot) if the == 'li' else None
        ds = cau(the, ruot, tt)
        anh = khep([sang_anh(c, next(dong)) if co_chu(c) else '' for c in ds])
        ra = [f'<span class="cau"><span class="vi">{c}</span><span class="en" lang="en">{a}</span></span>' if co_chu(c) else c
              for c, a in zip(khep(ds), anh)]
        return f'<{the}{tt}>{" ".join(ra)}{ve[0] if ve else ""}</{the}>'
    return doi_so(KHOI.sub(mot, bai))


def doi(vi, en):
    return f'<span class="vi">{vi}</span><span class="en" lang="en">{en}</span>'


def co_anh(ten):
    return ten == 'mo-dau' or 'song-ngu.js' in (DOC / f'{ten}.html').read_text('utf-8')


def lam(ten, dong):
    tep = DOC / f'{ten}.html'
    s = tep.read_text('utf-8')
    if co_anh(ten):
        sys.exit('Trang này đã có tiếng Anh, sửa thẳng trong tệp HTML.')
    bai = bai_cua(s)
    can = sum(1 for _ in liet_ke(bai))
    if can != len(dong):
        sys.exit(f'Cần {can} dòng, bản dịch có {len(dong)}.')
    am = re.search(r'data-am="([^"]*)"', s)[1]
    dau = s[:s.index('<body>')]
    dau = re.sub(r'<script src="doc.js.*?</script>',
                 '<link rel="stylesheet" href="song-ngu.css?v=2">\n<script src="song-ngu.js?v=2" defer></script>', dau)
    chuong, tua = TEN[ten]
    dau = dau.replace('</title>', f'</title>\n<meta name="title-en" content="{chuong} · {tua} | The Timeless Whole">', 1)

    def ke(m):
        dich = TEN[m[2]]
        them = '' if co_anh(m[2]) else ' (Vietnamese)'
        nhan = 'Previous' if 'truoc' in m[1] else 'Next'
        return f'<a {m[1]}href="{m[2]}.html"><small>{doi(m[3], nhan)}</small>{doi(m[4], f"{dich[0]} · {dich[1]}{them}")}</a>'
    cuoi = s[s.index('</article>') + 10:s.index('</main>')]
    cuoi = re.sub(r'<a (class="\w+" )href="([\w-]+)\.html"><small>(.*?)</small>(.*?)</a>', ke, cuoi)
    cuoi = re.sub(r'(<section class="binh-luan".*?<h2>)(.*?)(</h2>)',
                  lambda m: m[1] + doi(m[2], 'Comments and feedback') + m[3], cuoi, flags=re.S)
    tep.write_text(f'''{dau}<body data-mode="vi">
<a class="bo-qua" href="#noi-dung">{doi('Đến nội dung', 'Skip to content')}</a>
<header class="dau"><a href="/" class="hieu"><svg width="32" height="32" viewBox="0 0 40 40" fill="none" stroke="currentColor" aria-hidden="true"><circle cx="20" cy="20" r="12"/><ellipse cx="20" cy="20" rx="20" ry="6" transform="rotate(-38 20 20)"/><circle cx="31" cy="7" r="2" fill="currentColor"/></svg>William</a>
<div class="modes" role="group"><button type="button" data-m="vi" lang="vi">Tiếng Việt</button><button type="button" data-m="en" lang="en">English</button><button type="button" data-m="bi">Song ngữ</button></div>
<nav><button type="button" id="menu">{doi('Mục lục', 'Contents')}</button><button type="button" id="sm">A−</button><button type="button" id="lg">A+</button></nav></header>
<main id="noi-dung"><article data-am="{am}" data-am-en="am-thanh/{ten}-en.m4a">
{ghep(bai, dong)}
</article>{cuoi}</main>
<dialog id="contents"><button type="button" id="close">×</button><b>{doi('Mục lục', 'Contents')}</b><a href="index.html">{doi('Mục lục toàn sách ↗', 'Contents of the whole book ↗')}</a><div id="ds-muc"></div></dialog>
<footer id="may-doc" hidden></footer>
</body>
</html>
''', 'utf-8')
    # Trang liền trước và liền sau đã có tiếng Anh thì bỏ chữ "(Vietnamese)" ở liên kết tới trang này.
    for p in DOC.glob('*.html'):
        cu = p.read_text('utf-8')
        moi = cu.replace(f'{chuong} · {tua} (Vietnamese)', f'{chuong} · {tua}')
        if moi != cu:
            p.write_text(moi, 'utf-8')
    print(f'{ten}: {len(dong)} câu')


if __name__ == '__main__':
    ten = sys.argv[1]
    if sys.argv[2] == '--liet-ke':
        print('\n'.join(liet_ke(bai_cua((DOC / f'{ten}.html').read_text('utf-8')))))
    else:
        lam(ten, Path(sys.argv[2]).read_text('utf-8').rstrip('\n').split('\n'))
