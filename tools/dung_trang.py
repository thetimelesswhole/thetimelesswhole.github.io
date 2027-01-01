"""Dựng các trang đọc trong thư mục doc/ từ mô hình do trich_pdf.py tạo ra.

Dùng: python3 dung_trang.py THU_MUC_MO_HINH THU_MUC_GOC_KHO
"""
import sys, os, re, json, html, shutil
from urllib.parse import quote

REPO = 'thetimelesswhole/thetimelesswhole.github.io'
SACH = 'Học thuyết Cái toàn thể phi thời gian'
DR = 'https://drive.google.com/file/d/%s/view'
# (slug, nhãn, tên, mã tệp Drive, bản)
PHAN = [
    ('', [('mo-dau', 'Lời mở đầu', 'Cái Toàn Thể Phi Thời Gian', '1st5C6ELVePO4B3n4TUUE9KOlyLjgJbWQ', '')]),
    ('Phần I · Cái toàn thể và cá thể', [
        ('01', 'Chương 1', 'Từ cơ thể con người đến vũ trụ', '1_3VrO8EnxXw6RnbkW-e17JvXDj7u0Sov', '05'),
        ('02', 'Chương 2', 'Tính tương đối của cá thể', '1J0RTRFRqoV7VOhqFgS7y5JiXgn3kSG6i', '05'),
        ('03', 'Chương 3', 'Tính duy nhất của cái toàn thể', '1LAXtmQhqFpWwfU2fMkkpfE0Cap5GLIQq', '05')]),
    ('Phần II · Bản thể phi thời gian', [
        ('04', 'Chương 4', 'Vị trí của thời gian trong cái toàn thể', '1l2PoJGVNc4Blq6ubCdPfiSY3L3akTCz9', '07'),
        ('05', 'Chương 5', 'Không có khởi đầu, không có kết thúc', '1IT4mp6SHlGswaL_KvqhMY2ORMYJMuXL0', '07'),
        ('06', 'Chương 6', 'Sinh diệt và biến hóa trong cái toàn thể', '11QkvePxGPYcku41HGdfdntLH1822F6tE', '05')]),
    ('Phần III · Không Gian Riêng', [
        ('07', 'Chương 7', 'Không Gian Riêng của một hạt vật chất', '1wV1EnbOQnUHF8KCbkVK8_M6mQsP3DiQ5', '05'),
        ('08', 'Chương 8', 'Khi các Không Gian Riêng quần quyện', '1OyUMo072hkmk_ixsJ3h7O5tHxyi9b07Q', '07'),
        ('09', 'Chương 9', 'Từ sự quần quyện đến cách lý giải các lực', '1pXLGpLWhefvdFmVMwr0xOirAOxygFCFF', '03'),
        ('09a', 'Chương 9A', 'Đường hầm xuyên tâm Trái Đất', '141A9R5gpUInHOxqu3bD0Umx92JBoNwqJ', '01')]),
    ('Phần IV · Thời Gian Riêng', [
        ('10', 'Chương 10', 'Từ Không Gian Riêng đến Thời Gian Riêng', '1rONlLNqvbkHtJAH-ybo0GumV9KZ0Is4Q', '08'),
        ('11', 'Chương 11', 'Đồng hồ, sự kiện và người quan sát', '1G2_WsnuyU-AfC-5QkYt86QD0-w9XlpMb', '04'),
        ('12', 'Chương 12', 'Sự giãn nở của thời gian', '1Wnxt5v6GcTGqCXMroN_i6WQZIbiOs0sv', '03')]),
    ('Phần V · Gút Võng và Thời Khi', [
        ('13', 'Chương 13', 'Thời Khi và quan hệ giữa các Thời Gian Riêng', '1eIDEQUGDxOB4O3OXbxhCnJs7xATTnNky', '05'),
        ('14', 'Chương 14', 'Gút Võng và những ràng buộc của cá thể', '1Vn159JuxLAxJscQ0_CVnGuzYzh2viJ9D', '04'),
        ('15', 'Chương 15', 'Lịch sử vũ trụ trong cái toàn thể phi thời gian', '1z53fKiuIdEFv7p0IdhU__Ez1VcHs5-Uz', '05')]),
    ('Phần VI · Sự sống, ý thức và tuệ giác', [
        ('16', 'Chương 16', 'Sự sống và khả năng hình thành ý thức', '1nDb-O2BwkLG01wTfN8HnXa--iWjPK9IB', '05'),
        ('16a', 'Chương 16A', 'ADN và dấu vết của thông tin', '1apKHJXU9AOBJKjZACavDYAKVX3o62WKg', '02'),
        ('16b', 'Chương 16B', 'Bản chất của thông tin', '1FYKeqkqhGwc7PwruwQCW4nhFY6Zt3rMQ', '02'),
        ('17', 'Chương 17', 'Linh cảm, điềm báo và dự cảm', '1DgoZJHq-KrBZ7VZPCWA-3xtsYRG5GaIX', '03'),
        ('18', 'Chương 18', 'Trực chỉ nhân tâm, kiến tánh thành Phật', '1KQwenpCC95AY8opi5HGSPGtjtOLETP1f', '03'),
        ('19', 'Chương 19', 'Giới hạn của ngôn từ và tư duy', '1IburnUlWO35ywse0IOno76DNQd9vyk1E', '06')]),
    ('Cuối sách', [('ket-luan', 'Cuối sách', 'Kết luận và phụ lục', '1Hp44Dz0QdCYkg9ePAICGBtHyvbVO32sj', '05')]),
]
CH = [(p, *c) for p, cs in PHAN for c in cs]
TEP = lambda s: (s if not s[0].isdigit() else 'chuong-' + s) + '.html'
ID2 = {c[4]: TEP(c[1]) for c in CH}
ID2['1FbdAsAsfLTO0XB_e9zbwq40cmSSAvgG6'] = TEP('mo-dau')      # bản cũ của Lời mở đầu, đã bỏ vào thùng rác
ID2['1l30oU20U5ke641pc28xlavRwmlQjGi5I'] = 'index.html'        # Mục lục
e = lambda t: html.escape(t, quote=True)


def lien_ket(u, text):
    m = re.search(r'/d/([\w-]+)', u)
    if m and m.group(1) in ID2:
        h = ID2[m.group(1)]
        t = re.search(r'trang (\d+)', text)
        if t and h != 'index.html':
            h += '#trang-' + t.group(1)
        return f'href="{h}"'
    return f'href="{e(u)}" target="_blank" rel="noopener"'


def chu(rs, base=''):
    """run -> HTML. base: thuộc tính đã thể hiện bằng kiểu của cả khối ('b' hoặc 'i')."""
    o = ''
    for r in rs:
        if r.get('sup'):
            o = o.rstrip()
            o += f'<sup><a href="#ct-{r["t"]}" id="ref-{r["t"]}">{r["t"]}</a></sup>'
            continue
        t = e(r['t'])
        if r.get('i') and 'i' not in base: t = f'<em>{t}</em>'
        if r.get('b') and 'b' not in base: t = f'<strong>{t}</strong>'
        if r.get('u'): t = f'<a {lien_ket(r["u"], "".join(x["t"] for x in rs if x.get("u") == r["u"]))}>{t}</a>'
        o += t
    return o.strip()


TXT = lambda b: re.sub(r'\s+', ' ', ''.join(r['t'] for r in b.get('r', []) if not r.get('sup'))).strip()


def than_trang(slug, pages, alts):
    o, muc, chuthich, da = [], [], [], set()
    ngay = ''
    for p in pages:
        n = p['page']
        o.append(f'<span class="trang" id="trang-{n}" title="Trang {n} của bản PDF">tr. {n}</span>')
        bl = p['blocks']
        kick = ''
        k_alt = 0
        for i, b in enumerate(bl):
            k, t = b['k'], TXT(b)
            if n == 1 and slug != 'ket-luan':
                if k == 'kicker' or (k == 'cap' and re.fullmatch(r'\d\d\.\d\d\.\d{4}', t)):
                    if k == 'cap': ngay = t
                    continue
                if k == 'h1':
                    continue
            if k == 'kicker':
                if i + 1 < len(bl) and bl[i + 1]['k'] == 'h1':
                    kick = t
                else:
                    o.append(f'<p class="dau-muc">{e(t)}</p>')
                continue
            if k in ('h1', 'h2', 'h4'):
                m = re.match(r'(\d+[AB]?(?:\.\d+)+)\s*(.*)', t)
                if m:
                    cap = 2 if m.group(1).count('.') == 1 else 3
                    i_d = 'muc-' + m.group(1).lower().replace('.', '-')
                    nd = f'<span class="so">{m.group(1)}</span> {e(m.group(2))}'
                elif k == 'h4':
                    o.append(f'<h4>{chu(b["r"], "b")}</h4>')
                    continue
                else:
                    cap = 2 if slug in ('ket-luan', 'mo-dau') else 3
                    i_d = f'y-{n}-{i}'
                    nd = (f'<span class="nhan">{e(kick)}</span> ' if kick else '') + e(t)
                    kick = ''
                o.append(f'<h{cap} id="{i_d}">{nd}</h{cap}>')
                muc.append((cap, i_d, t))
            elif k == 'luandiem': o.append(f'<blockquote class="luan-diem"><p>{chu(b["r"], "b")}</p></blockquote>')
            elif k == 'key': o.append(f'<p class="ket">{chu(b["r"], "b")}</p>')
            elif k == 'ask': o.append(f'<p class="hoi">{chu(b["r"], "i")}</p>')
            elif k == 'kinhh': o.append(f'<p class="kinh-ten">{chu(b["r"], "b")}</p>')
            elif k == 'kinh': o.append(f'<p class="kinh">{chu(b["r"])}</p>')
            elif k == 'cap': o.append(f'<p class="ghi">{chu(b["r"])}</p>')
            elif k == 'sp': o.append(f'<p class="phu">{chu(b["r"])}</p>')
            elif k == 'label': o.append(f'<p class="nhan-dong{" dien" if slug == "ket-luan" and n == 8 else ""}">{chu(b["r"], "b")}</p>')
            elif k == 'ky': o.append(f'<p class="ky">{e(t)}</p>')
            elif k == 'ref': o.append(f'<p class="tl" id="tl-{b["n"]}"><span>[{b["n"]}]</span> {chu(b["r"])}</p>')
            elif k == 'video':
                o.append(f'<p class="video"><a href="{e(b["u"])}" target="_blank" rel="noopener">▶&nbsp; {e(b["t"].strip())}</a></p>')
            elif k == 'table':
                rows = b['rows']
                h = ''.join(f'<th scope="col">{chu(c, "b")}</th>' for c in rows[0])
                bd = ''.join('<tr>' + ''.join(f'<td>{chu(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
                o.append(f'<div class="bang"><table><thead><tr>{h}</tr></thead><tbody>{bd}</tbody></table></div>')
            elif k == 'fig':
                al = alts.get(f'{slug}:{n}:{k_alt}') or '. '.join(b['txt'])
                k_alt += 1
                if not al:
                    nx = next((TXT(x) if x['k'] == 'cap' else x['t'].replace('Xem video trên Drive', '').strip(' /') for x in bl[i + 1:] if x['k'] in ('cap', 'video')), '') or b['src']
                    al = 'Hình minh họa: ' + nx
                nho = ' nho' if b['pw'] < 300 else ''
                o.append(f'<figure class="hinh{nho}"><a href="hinh/{b["src"]}" target="_blank" title="Mở hình lớn">'
                         f'<img src="hinh/{b["src"]}" width="{b["w"]}" height="{b["h"]}" loading="lazy" alt="{e(al)}"></a></figure>')
            elif k == 'p': o.append(f'<p>{chu(b["r"])}</p>')
            else: raise SystemExit(f'khối lạ {k} {slug} {n}')
        rieng = []
        for c in p['notes']:
            if 'n' in c:
                chuthich.append(f'<li id="ct-{c["n"]}" value="{c["n"]}">{chu(c["r"])} <a class="ve" href="#ref-{c["n"]}" aria-label="Về chỗ dẫn {c["n"]}">↩</a></li>')
            else:
                lab = f'<strong>{e(c["lab"])}</strong> ' if c.get('lab') else ''
                rieng.append(f'<li>{lab}{chu(c["r"])}</li>')
        if rieng:
            o.append('<aside class="nguon"><ul>' + ''.join(rieng) + '</ul></aside>')
    if chuthich:
        o.append('<section class="chu-thich"><h2 id="chu-thich">Chú thích</h2><ol>' + ''.join(chuthich) + '</ol></section>')
    return '\n'.join(o), muc, ngay


NUT_NGHE = '<div class="nghe"><button type="button" data-am="am-thanh/%s.m4a">Nghe</button><span role="status"></span></div>'
DAU = '''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="{loai}">
<link rel="canonical" href="https://thetimelesswhole.github.io/doc/{tep}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=Lora:ital,wght@0,400..700;1,400..700&display=swap">
<link rel="stylesheet" href="doc.css?v=nghe-4">
<script src="doc.js?v=nghe-4" defer></script>
</head>
<body>
<a class="bo-qua" href="#noi-dung">Đến nội dung</a>
<header class="dau{lop}"><a href="/">{sach}</a>
{nghe}<nav><a href="index.html">Mục lục</a>
<button type="button" id="co-chu" aria-label="Đổi cỡ chữ">A+</button></nav></header>
'''


def main(src, goc):
    out = os.path.join(goc, 'doc')
    os.makedirs(out, exist_ok=True)
    alts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mo_ta_hinh.json')))
    issues = json.load(open(os.path.join(out, 'binh-luan.json'))) if os.path.exists(os.path.join(out, 'binh-luan.json')) else {}
    shutil.rmtree(os.path.join(out, 'hinh'), ignore_errors=True)
    shutil.copytree(os.path.join(src, 'hinh'), os.path.join(out, 'hinh'))
    ml = []
    for i, (phan, slug, nhan, ten, did, ban) in enumerate(CH):
        f = os.path.join(src, slug + '.json')
        if not os.path.exists(f):
            than, muc, ngay = (f'<p class="phu">Nội dung chương này đang được chuyển lên trang. Mời đọc <a {"href=" + chr(34) + DR % did + chr(34)}>bản PDF</a>.</p>', [], '')
            print('  thiếu', slug)
        else:
            than, muc, ngay = than_trang(slug, json.load(open(f)), alts)
        ml.append((slug, muc))
        tep = TEP(slug)
        full = f'{nhan} · {ten}'
        h = DAU.format(title=e(f'{full} | {SACH}'), desc=e(f'{full}. {phan or SACH}. Tác giả William.'), tep=tep, sach=SACH, loai='article', lop=' co-nghe', nghe=NUT_NGHE % tep.removesuffix('.html'))
        h += f'<main id="noi-dung"><article>\n<header class="ten"><p class="phan">{e(phan or SACH)}</p><p class="chuong">{e(nhan)}</p><h1>{e(ten)}</h1>'
        meta = ['William'] + ([f'Bản {ban}'] if ban else []) + ([ngay] if ngay else [])
        h += f'<p class="ban">{" · ".join(meta)} · <a href="{DR % did}" target="_blank" rel="noopener">Bản PDF</a></p></header>\n<div class="nghe nghe-bai"><button type="button">Nghe</button><span role="status"></span></div>\n'
        if len(muc) > 1:
            h += '<details class="muc"><summary>Trong chương này</summary><ul>' if slug not in ('mo-dau', 'ket-luan') else '<details class="muc"><summary>Trong phần này</summary><ul>'
            h += ''.join(f'<li class="c{c}"><a href="#{d}">{e(t)}</a></li>' for c, d, t in muc) + '</ul></details>\n'
        h += than + '\n</article>\n<nav class="ke" aria-label="Chuyển chương">'
        for j, chu_, cl in ((i - 1, 'Trước', 'truoc'), (i + 1, 'Tiếp theo', 'sau')):
            if 0 <= j < len(CH):
                h += f'<a class="{cl}" href="{TEP(CH[j][1])}"><small>{chu_}</small>{e(CH[j][2] + " · " + CH[j][3])}</a>'
        td = f'Bình luận · {full}'
        moi = f'https://github.com/{REPO}/issues/new?title={quote(td)}'
        so = issues.get(slug)
        link = f'https://github.com/{REPO}/issues/{so}#new_comment_field' if so else moi
        h += (f'</nav>\n<section class="binh-luan" id="binh-luan" data-repo="{REPO}" data-issue="{so or ""}"><h2>Bình luận và góp ý</h2>'
              f'<p>Mời bạn nêu câu hỏi, phản biện hoặc góp ý cho {"chương này" if slug[0].isdigit() else "phần này"}. Bình luận được đăng công khai và cần một tài khoản GitHub miễn phí.</p>'
              f'<div class="ds" aria-live="polite"></div><p><a class="nut" href="{e(link)}" target="_blank" rel="noopener">Viết bình luận</a></p></section>\n</main>\n</body>\n</html>\n')
        open(os.path.join(out, tep), 'w').write(h)
    # mục lục
    h = DAU.format(title=e('Mục lục | ' + SACH), desc=e('Mục lục 6 phần, 22 chương. Đọc toàn văn trên web.'), tep='', sach=SACH, loai='book', lop='', nghe='')
    h += f'<main id="noi-dung"><header class="ten"><p class="phan">William</p><h1>{SACH}</h1><p class="ban">Mục lục · 6 phần, 22 chương</p></header>\n'
    d = dict(ml)
    for phan, cs in PHAN:
        h += f'<section class="ml">' + (f'<h2>{e(phan)}</h2>' if phan else '') + '<ol>'
        for slug, nhan, ten, *_ in cs:
            sub = [x for x in d[slug] if x[0] == 2 and (slug[0].isdigit())]
            h += f'<li><a class="c" href="{TEP(slug)}"><small>{e(nhan)}</small>{e(ten)}</a>'
            if sub: h += '<ul>' + ''.join(f'<li><a href="{TEP(slug)}#{i_}">{e(t)}</a></li>' for _, i_, t in sub) + '</ul>'
            h += '</li>'
        h += '</ol></section>\n'
    open(os.path.join(out, 'index.html'), 'w').write(h + '</main>\n</body>\n</html>\n')


if __name__ == '__main__':
    main(*sys.argv[1:3])
