"""Trích bản thảo PDF thành mô hình khối (JSON) và hình minh họa.

Dùng: python3 trich_pdf.py THU_MUC_PDF THU_MUC_RA
Giữ nguyên văn: script chỉ nhận dạng kiểu chữ, không thay đổi câu chữ.
"""
import sys, os, re, json, glob, io
import pymupdf as fitz
from PIL import Image
from multiprocessing import Pool

# Vùng hình khoanh tay cho những trang ghép nhiều lớp ảnh và chữ (đơn vị điểm trên trang PDF)
HINH_TAY = {
    ('02', 11): [(55, 204, 540, 347.5)],
    ('02', 12): [(55, 236, 540, 547)],
    ('02', 13): [(57, 167, 537, 463), (55, 470, 540, 584)],
    ('02', 14): [(57, 184, 213, 324), (219, 184, 375, 324), (381, 184, 537, 324)],
    ('02', 15): [(57, 180, 293, 399), (301, 180, 537, 399)],
    ('02', 16): [(57, 181, 293, 398), (301, 181, 537, 398)],
}


def lines_of(page):
    links = [(fitz.Rect(l['from']), l.get('uri')) for l in page.get_links() if l.get('uri')]
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            spans = []
            for s in l['spans']:
                if not s['text']:
                    continue
                r = fitz.Rect(s['bbox'])
                uri = None
                for lr, u in links:
                    i = r & lr
                    if not i.is_empty and i.width > .5 * min(r.width, lr.width) and i.height > .4 * min(r.height, lr.height):
                        uri = u
                        break
                spans.append(dict(t=s['text'], f=s['font'].split('+')[-1].replace(' ', ''), z=round(s['size'], 1),
                                  c='%06x' % s['color'], u=uri, x0=r.x0, x1=r.x1))
            if any(s['t'].strip() for s in spans):
                x0, y0, x1, y1 = l['bbox']
                out.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, s=spans))
    # gộp các đoạn cùng dòng
    out.sort(key=lambda l: (round((l['y0'] + l['y1']) / 2), l['x0']))
    return out


def main_span(l):
    return max((s for s in l['s'] if s['t'].strip()), key=lambda s: len(s['t'].strip()))


def kind(l):
    s = main_span(l)
    f, z, c = s['f'], s['z'], s['c']
    bold, ital, lora = 'Bold' in f, 'Italic' in f, 'Lora' in f
    if lora and bold:
        if c == '132d40':
            return 'h1' if z >= 19 else 'h2'
        if c == '174f50':
            return 'luandiem'
        if c == '00665e':
            return 'h4' if z == 13.0 else 'key'
    if lora and (ital or c in ('155a59', '125e5e')):
        return 'ask'
    if lora:
        return 'kinh' if c == '192f40' else 'p'
    if bold:
        if c == '935029' or (c == '00665e' and z == 11.0 and re.match(r'CHƯƠNG', s['t'])):
            return 'kicker'
        if z >= 12 and c == '125e5e':
            return 'h2' if re.match(r'\s*\d+[AB]?\.\d', s['t']) else 'h4'
        if c == '145f60':
            return 'kinhh'
        if c == '00665e' and z == 10.5:
            return 'cap'
        return 'label'
    if 'Plex' in f or 'DejaVu' in f:
        return 'cap' if z <= 11 and c == '425c66' else 'sp'
    return 'p'


def runs(ls):
    """Nối các dòng của một đoạn thành danh sách run."""
    out = []
    for i, l in enumerate(ls):
        for s in l['s']:
            f = s['f']
            r = dict(t=s['t'])
            if s['z'] < 8 and s['t'].strip().isdigit():
                r = dict(t=s['t'].strip(), sup=1)
            else:
                if 'Bold' in f: r['b'] = 1
                if 'Italic' in f: r['i'] = 1
                if s['u']: r['u'] = s['u']
            k = {x: r.get(x) for x in ('b', 'i', 'u', 'sup')}
            if out and {x: out[-1].get(x) for x in ('b', 'i', 'u', 'sup')} == k and not r.get('sup'):
                out[-1]['t'] += r['t']
            else:
                out.append(r)
        if i < len(ls) - 1 and not out[-1]['t'].endswith(' '):
            if out[-1].get('sup'):
                out.append(dict(t=' '))
            else:
                out[-1]['t'] += ' '
    for r in out:
        r['t'] = re.sub(r'\s+', ' ', r['t'])
    return out


def group(ls):
    """Tách đoạn theo khoảng cách dòng."""
    res = []
    for l in ls:
        k = kind(l)
        l['k'] = k
        z = main_span(l)['z']
        if res and res[-1][0]['k'] == k:
            p = res[-1][-1]
            d = l['y0'] - p['y0']
            same = [b['y0'] - a['y0'] for a, b in zip(ls, ls[1:])
                    if kind(a) == k == kind(b) and abs(main_span(a)['z'] - z) < .3 > abs(main_span(b)['z'] - z) and 5 < b['y0'] - a['y0'] < 1.85 * z]
            lim = min(same) * 1.14 if same else 1.85 * z
            noi = (not re.search(r'[.?!:”…]\s*\d*\s*$', ''.join(s['t'] for s in p['s']))
                   and l['s'][0]['t'].strip()[:1].islower() and d < 2.3 * z)
            tu = re.split(r'\s', ''.join(s['t'] for s in l['s']).strip())[0]
            het = (re.search(r'[.?!”]\s*\d*\s*$', ''.join(s['t'] for s in p['s'])) and p['x1'] + 7 * len(tu) + 8 < 534
                   and same and d > min(same) * 1.07)
            if d <= 5 or noi or (d <= lim and not het and abs(l['x0'] - res[-1][0]['x0']) < 25):
                res[-1].append(l)
                continue
        res.append([l])
    return res


def is_rule(d):
    r = d['rect']
    return r.height < 2.5 and r.width > 60


def gop_tai_lieu(blocks):
    """Danh mục cuối sách: gộp số [n], tên và mô tả; gắn liên kết "Mở nguồn"."""
    out = []
    txt = lambda b: ''.join(r['t'] for r in b.get('r', [])).strip()
    for b in blocks:
        t = txt(b)
        if b['k'] == 'kicker' and re.fullmatch(r'\[\d+\]', t):
            prev = [out.pop()] if out and out[-1]['k'] == 'label' and out[-1].get('x', 0) > 80 else []
            out.append(dict(k='ref', n=t[1:-1], y=b['y'], r=[r for p in prev for r in p['r']] + [dict(t=' ')]))
        elif b['k'] in ('sp', 'label') and b.get('x', 0) > 80 and out and out[-1]['k'] == 'ref' and (b['k'] == 'sp' or not out[-1]['r'][:-1]):
            out[-1]['r'] += b['r']
        elif t.startswith('Mở nguồn') and out:
            out[-1]['r'] = out[-1]['r'] + [dict(t=' ')] + b['r']
        else:
            out.append(b)
    return out


def page_model(doc, pno, slug, outdir, figs):
    page = doc[pno]
    ls = [l for l in lines_of(page) if 60 < l['y0'] < 786]
    dr = []
    note_y = None
    rows, bars = [], []
    for d in page.get_drawings():
        r = d['rect']
        if r.y0 < 60 or r.y0 > 784 or r.height > 450:
            continue
        if is_rule(d) and r.x0 < 60 and 80 < r.width < 160 and r.y0 > 400:
            note_y = min(note_y or 999, r.y0)
            continue
        if is_rule(d) and r.width > 440:
            continue
        if r.width < 3 and r.x0 < 62 and r.height > 15:
            continue
        if d['type'] == 'f' and r.x0 < 62 and r.width > 440 and 15 < r.height < 45:
            rows.append((r, d.get('fill')))
            continue
        dr.append(r)
    blocks = []
    used = set()
    # thanh "Xem video"
    for r, fill in list(rows):
        inside = [i for i, l in enumerate(ls) if r.y0 - 1 <= (l['y0'] + l['y1']) / 2 <= r.y1 + 1]
        t = ' '.join(s['t'] for i in inside for s in ls[i]['s'])
        if 'Xem' in t and 'Drive' in t:
            uri = next((s['u'] for i in inside for s in ls[i]['s'] if s['u']), None)
            if not uri:
                for l in page.get_links():
                    if l.get('uri') and fitz.Rect(l['from']).intersects(r): uri = l['uri']
            blocks.append(dict(k='video', y=r.y0, t=re.sub(r'\s+', ' ', t), u=uri))
            used.update(inside)
            rows = [x for x in rows if x[0] != r]
            dr = [x for x in dr if not r.contains(x)]
    # bảng
    rows.sort(key=lambda x: x[0].y0)
    tabs = []
    for r, fill in rows:
        if any(abs(r.y0 - q.y0) < 2 for t in tabs for q in t):
            continue
        if tabs and abs(tabs[-1][-1].y1 - r.y0) < 3:
            tabs[-1].append(r)
        else:
            tabs.append([r])
    for t in tabs:
        cells = []
        for r in t:
            row = [i for i, l in enumerate(ls) if r.y0 - 1 <= (l['y0'] + l['y1']) / 2 <= r.y1 + 1 and i not in used]
            used.update(row)
            cells.append(row)
        if len(cells[0]) < 2:
            print('  ? bảng lạ', slug, pno + 1, [ls[i]['s'][0]['t'] for i in cells[0]])
        cen = [(ls[i]['x0'] + ls[i]['x1']) / 2 for i in cells[0]]
        data = []
        for row in cells:
            cols = [[] for _ in cen]
            for i in row:
                c = (ls[i]['x0'] + ls[i]['x1']) / 2
                j = min(range(len(cen)), key=lambda j: abs(cen[j] - c))
                cols[j].append(ls[i])
            data.append([runs(c) if c else [] for c in cols])
        blocks.append(dict(k='table', y=t[0].y0, rows=data))
        full = (fitz.Rect(t[0]) | t[-1]) + (-8, -8, 8, 8)
        dr = [x for x in dr if not (full.x0 <= x.x0 and full.y0 <= x.y0 and x.x1 <= full.x1 and x.y1 <= full.y1)]
    # hình: ảnh nhúng + nét vẽ
    regs = [fitz.Rect(i['bbox']) for i in page.get_image_info() if i['bbox'][2] - i['bbox'][0] > 30]
    v = None
    for x in dr:
        if x.y0 > (note_y or 999):
            continue
        x = fitz.Rect(x.x0 - 1, x.y0 - 1, x.x1 + 1, x.y1 + 1)
        if any(g.intersects(x) for g in regs):
            continue
        v = x if v is None else v | x
    if v is not None and v.height > 8:
        # nhãn chữ sát hình
        grow = True
        while grow:
            grow = False
            for i, l in enumerate(ls):
                if i in used or 'Lora' in main_span(l)['f'] or kind(l) == 'cap' and main_span(l)['z'] >= 11:
                    continue
                lr = fitz.Rect(l['x0'], l['y0'], l['x1'], l['y1'])
                near = fitz.Rect(v.x0 - 60, v.y0 - 14, v.x1 + 60, v.y1 + 8)
                txt = ''.join(s['t'] for s in l['s']).strip()
                if re.match(r'Hình \d', txt) or lr.y0 > v.y1 - 2 and lr.width > 300:
                    continue
                if near.intersects(lr) and not v.contains(lr):
                    v |= lr
                    grow = True
        regs.append(v + (-4, -4, 4, 4))
    regs = [fitz.Rect(r) for r in HINH_TAY.get((slug, pno + 1), [])] or regs
    for g in regs:
        g = fitz.Rect(max(g.x0, 40), g.y0, min(g.x1, 560), g.y1)
        txt = []
        for i, l in enumerate(ls):
            c = fitz.Point((l['x0'] + l['x1']) / 2, (l['y0'] + l['y1']) / 2)
            if i not in used and g.contains(c):
                used.add(i)
                txt.append(''.join(s['t'] for s in l['s']).strip())
        n = len(figs) + 1
        name = f'{slug}-hinh-{n:02d}.webp'
        zoom = min(3.4, 1700 / g.width)
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=g)
        im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
        im.save(os.path.join(outdir, 'hinh', name), quality=84, method=6)
        figs.append(name)
        blocks.append(dict(k='fig', y=g.y0, src=name, w=im.width, h=im.height, txt=txt, pw=round(g.width), page=pno + 1))
    rest = [l for i, l in enumerate(ls) if i not in used]
    body = [l for l in rest if not note_y or l['y0'] < note_y - 2]
    notes = [l for l in rest if note_y and l['y0'] >= note_y - 2]
    # danh mục tài liệu cuối sách
    for g in group(body):
        blocks.append(dict(k=g[0]['k'], y=g[0]['y0'], x=g[0]['x0'], r=runs(g)))
    blocks.sort(key=lambda b: (b['y'], b.get('x', 0)))
    blocks = gop_tai_lieu(blocks)
    # chú thích cuối trang
    nl = []
    for l in notes:
        s0 = next(s for s in l['s'] if s['t'].strip())
        if s0['z'] < 7:                                   # số chú thích
            rest_l = dict(l, s=[s for s in l['s'] if s is not s0])
            nl.append(dict(n=s0['t'].strip(), ls=[rest_l] if any(s['t'].strip() for s in rest_l['s']) else []))
        elif 'Bold' in s0['f'] and l['x0'] < 60 and l['x1'] < 99:   # nhãn "Ghi chú", "[35]"
            nl.append(dict(lab=''.join(s['t'] for s in l['s']).strip(), ls=[]))
        elif l['x0'] > 62 and nl:
            nl[-1]['ls'].append(l)
        else:
            nl.append(dict(ls=[l]))
    nn = [dict({k: v for k, v in n.items() if k != 'ls'}, r=runs(n['ls'])) for n in nl]
    for b in blocks:
        b.pop('y'); b['x'] = round(b.get('x', 0))
    return dict(page=pno + 1, blocks=blocks, notes=nn)


def main(src, out):
    os.makedirs(os.path.join(out, 'hinh'), exist_ok=True)
    fs = sorted(glob.glob(os.path.join(src, '*.pdf')))
    with Pool() as pool:
        for m in pool.imap(mot_tep, [(f, out) for f in fs]):
            print(m)


def loi_mo_dau(doc, slug, out):
    """Lời mở đầu soạn bằng Word, kiểu chữ khác các chương: tách đoạn theo thụt đầu dòng."""
    pages = []
    for i, p in enumerate(doc):
        ls = [dict(x0=l['bbox'][0], y0=l['bbox'][1], t=''.join(s['text'] for s in l['spans']))
              for b in p.get_text('dict')['blocks'] for l in b.get('lines', [])]
        ls = sorted((l for l in ls if l['t'].strip()), key=lambda l: l['y0'])
        bl = []
        for l in ls:
            if l['x0'] > 110 or not bl:
                bl.append(dict(k='p', x=57, r=[dict(t='')]))
            bl[-1]['r'][0]['t'] = re.sub(r'\s+', ' ', bl[-1]['r'][0]['t'] + ' ' + l['t']).strip()
        for b in bl:
            t = b['r'][0]['t']
            if t == 'WILLIAM':
                b['k'] = 'ky'
            elif not re.search(r'[.?:]$', t):
                b['k'] = 'h2'
        if i == 0:
            bl[0]['k'], bl[1]['k'] = 'kicker', 'h1'
            g = fitz.Rect(p.get_image_info()[0]['bbox']) + (5, 0, 0, 0)
            pix = p.get_pixmap(matrix=fitz.Matrix(4, 4), clip=g)
            im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
            im.save(os.path.join(out, 'hinh', 'mo-dau-hinh-01.webp'), quality=86, method=6)
            bl.insert(3, dict(k='fig', x=0, src='mo-dau-hinh-01.webp', w=im.width, h=im.height, txt=[], pw=480, page=1))
        pages.append(dict(page=i + 1, blocks=bl, notes=[]))
    return pages


def mot_tep(a):
    f, out = a
    slug = os.path.basename(f)[:-4]
    doc = fitz.open(f)
    if slug == 'mo-dau':
        json.dump(loi_mo_dau(doc, slug, out), open(os.path.join(out, slug + '.json'), 'w'), ensure_ascii=False, indent=1)
        return 'mo-dau'
    figs = []
    pages = [page_model(doc, i, slug, out, figs) for i in range(len(doc))]
    json.dump(pages, open(os.path.join(out, slug + '.json'), 'w'), ensure_ascii=False, indent=1)
    return f'{slug} {len(pages)} trang {len(figs)} hình'


if __name__ == '__main__':
    main(*sys.argv[1:3])
