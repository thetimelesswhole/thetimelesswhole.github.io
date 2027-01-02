"""Giọng đọc tiếng Anh cho các trang đã có bản dịch, bằng Kokoro-82M (Apache 2.0, chạy tại chỗ, miễn phí).

    pip install onnxruntime soundfile numpy 'misaki[en]'     # cần thêm ffmpeg
    python tools/tieng_anh.py               # mọi trang có chữ tiếng Anh thay đổi
    python tools/tieng_anh.py --kiem-tra    # chỉ xem trang nào đang lệch

Mô hình tải từ huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped vào thư mục KOKORO.
Mô hình cho biết thời lượng từng âm, nên thời điểm từng chữ lấy thẳng từ đó.
"""
import hashlib, json, os, re, subprocess, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / 'doc'
AM = DOC / 'am-thanh'
GIONG = os.environ.get('GIONG_ANH', 'bm_george')
KHO = Path(os.environ.get('KOKORO', Path(tempfile.gettempdir()) / 'kokoro'))
GOC = 'https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/resolve/main/'
HZ = 24000
NGHI = {'h1': 1.1, 'h2': .9, 'h3': .8, 'h4': .7}
DEM = Path(tempfile.gettempdir()) / 'doc-tieng-anh'
# Tên Việt và chữ khó: âm viết theo bảng của Kokoro.
AM_RIENG = {
    'Thời Khi': 'tʰˈɜi kʰˈi', 'Gút Võng': 'ɡˈut vˈɒŋ', 'Satipaṭṭhāna Sutta': 'sˌʌtɪpətˈɑːnə sˈʊtə',
    'Hafele': 'hˈAfəli', 'Laetoli': 'lˌItˈQli',
}
def phut(m):
    """Mốc trong phim, 01:40 đọc là 1 minute 40."""
    p, g = int(m[1]), int(m[2])
    dai = lambda n, t: f'{n} {t}' + ('s' if n != 1 else '')
    return ' '.join(([dai(p, 'minute')] if p else []) + ([dai(g, 'second')] if g else []))


VIET_LAI = [(r'\bMN (\d+)', r'Majjhima Nikaya \1'), (r'\bIASP\b', 'I.A.S.P.'), (r'±', 'plus or minus'), (r' · ', ', '),
            (r'(?<=\d) ?µm/s²', ' micrometres per second squared'), (r'(?<=\d) ?m/s²', ' metres per second squared'),
            (r'(?<=\d) ?m/s\b', ' metres per second'), (r'(?<=\d) ?km/s\b', ' kilometres per second'), (r'(?<=\d) ?km/h\b', ' kilometres per hour'),
            (r'(?<=\d) ?°C', ' degrees Celsius'), (r'(?<=\d) ?°', ' degrees'), (r'(?<=\d) ?km\b', ' kilometres'), (r'(?<=\d) ?cm\b', ' centimetres'),
            (r'(?<=\d) ?mm\b', ' millimetres'), (r'(?<=\d) ?µm\b', ' micrometres'), (r'(?<=\d) ?nm\b', ' nanometres'), (r'(?<=\d) m\b(?!/)', ' metres'),
            (r'(?<=\d) ?m²/s²', ' metres squared per second squared'), (r'√\(GM/g\*\)', 'the square root of G M over g star'),
            (r'\b(\d?)GM/\(bc²\)', r'\1 G M over b c squared'), (r'GM/r²', 'G M over r squared'), (r'GM/R²', 'G M over R squared'), (r'\bg\*', 'g star'),
            (r' ?× ?10⁻¹⁵', ' times 10 to the minus 15'), (r'\b1/125\b', '1 over 125'), (r'\bM87\*', 'M 87 star'),
            (r'C₂H₆O', 'C 2 H 6 O'), (r'[−–](?=\d)', 'minus '), (r'\bminute 0(\d):(\d\d)\b', r'minute \1, second \2'), (r'\b0(\d):(\d\d)\b', phut)]
# Công thức và số mũ xếp trước các luật trên; câu không có ký hiệu thì lời đọc giữ nguyên.
MU = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')
VIET_LAI = [
    (r'Saṃyutta Nikāya', 'Samyutta Nikaya'), (r'\[(\d+), (\d+)\]', r'\1 and \2'), (r'(?<=[.!?”] )\[(\d+a?)\](?= |$)', r'\1.'), (r'¹⁵N', 'N 15'), (r'¹⁴N', 'N 14'),
    (r'\bkT ln 2\b', 'k T times the natural logarithm of 2'), (r'(?<=\d) K\b', ' kelvin'),
    (r'^9A\.(\d) ', r'9 A, \1. '), (r'η\(Ti,Pt\) = \[', 'eta for titanium and platinum equals '), (r'\(systematic\)\]', '(systematic)'),
    (r'(?<=[A-Z0-9\]]) / (?=\[?\d|[A-Z]{2})', ', '),
    (r'^((?:APPENDIX|CONCLUSION|THREE DIRECTIONS|SOURCES|REFERENCES)\b[^a-z]*[A-Z0-9\]]) (?=[A-Z][a-z]|A [a-z])', r'\1. '),
    (r'\bOne µm\b', 'One micrometre'), (r'(?<!\d)(?<!\d )µm/s²', 'micrometres per second squared'),
    (r'π√\(R³/GM\)', 'pi times the square root of R cubed over G M'),
    (r'√\(1 − v²/c²\)', 'the square root of 1 minus v squared over c squared'),
    (r'√\[\(1 − a/r\)/\(1 − a/R\)\]', 'the square root of 1 minus a over small r, divided by 1 minus a over big R'),
    (r'\b1 − v²/c²', '1 minus v squared over c squared'), (r'\b1 − 2GM/\(rc²\)', '1 minus 2 G M over r c squared'),
    (r'c²\(Δt\)² − \(Δx\)² = 0', 'c squared delta t squared, minus delta x squared, equals 0'),
    (r'= −GMx/R³', 'equals minus G M x over R cubed'), (r'g = −∇Φ', 'g equals minus the gradient of phi'),
    (r'Φ\(r\) = −GM\(3R² − r²\)/\(2R³\)', 'phi of r equals minus G M times 3 R squared minus r squared, over 2 R cubed'),
    (r'Φ = −3GM/\(2R\)', 'phi equals minus 3 G M over 2 R'), (r'Φ = −GM/R', 'phi equals minus G M over R'),
    (r'\[Φ\(r\) − Φ\(R\)\]/c²', 'phi of small r minus phi of big R, over c squared'),
    (r'2GMR/D³', '2 G M R over D cubed'), (r'2GM/c²', '2 G M over c squared'), (r'GMm/r²', 'G M m over r squared'), (r'\bm/\(3M\)', 'm over 3 M'),
    (r'E² = m²c⁴ \+ p²c²', 'E squared equals m squared c to the 4, plus p squared c squared'),
    (r'E = mc²', 'E equals m c squared'), (r'E/c²', 'E over c squared'),
    (r'Δf/f ≈ gΔh/c²', 'delta f over f is approximately g delta h over c squared'), (r'gΔh/c²', 'g delta h over c squared'),
    (r'\(m/s²\)', 'in metres per second squared'), (r'(?<=\d) ?cm⁻¹', ' per centimetre'), (r'(?<=\d) ?ns\b', ' nanoseconds'), (r'(?<=\d) ?µs\b', ' microseconds'),
    (r'1/\(1 \+ z\)', '1 over 1 plus z'), (r'\(1 \+ z\)', '1 plus z'), (r'\b1 \+ z\b', '1 plus z'), (r'\bz = (?=\d)', 'z equals '),
    (r'\b4 \+ n\b', '4 plus n'), (r'\b3 \+ N\b', '3 plus N'),
    (r' ?× ?10⁻(?!¹⁵)([⁰¹²³⁴-⁹]+)', lambda m: ' times 10 to the minus ' + m[1].translate(MU)),
    (r' ?× ?10([⁰¹²³⁴-⁹]+)', lambda m: ' times 10 to the ' + m[1].translate(MU)), (r'(?<![\w])\+(?=\d)', 'plus '),
    (r'(?<=(?:in|of|th) )\[(\d+)\]', r'source \1'), (r'zero at infinity, is −GM/R', 'zero at infinity, is minus G M over R'),
    (r'1/\(√2 nσ\)', '1 over the square root of 2 times n sigma'), (r'λ = ', 'lambda equals '), (r'\bR ln 2\b', 'R times the natural logarithm of 2'),
    (r'ΔS = ', 'delta S equals '), (r'ν₀', 'nu zero'), (r'2A \|cos\(φ/2\)\|', '2 A times the absolute value of the cosine of phi over 2'),
    (r'x = A sin θ and y = A sin\(θ \+ φ\)', 'x equal A sine theta, and let y equal A sine of theta plus phi'), (r'\b([FG])/1 plus z', r'\1 over 1 plus z'),
    (r'= A/q\b', 'equals A over q'), (r'\bA/q\b', 'A over q'), (r'\b1/q\b', '1 over q'), (r'\bF/G\b', 'F over G'), (r'\b1/A\b', '1 over A'),
    (r'\bA × h\b', 'big A times h'), (r'\bΔh\b', 'delta h'), (r'\bE3/E2\b', 'E3 over E2'), (r'\bR/2\b', 'R over 2'),
    # ’s ngay trước dấu câu bị tách ra đọc thành chữ S
    (r'(?<=\w)’s(?=[.,;:!?…”)]|$)', "'s"),
] + VIET_LAI
AM_RIENG['Majjhima Nikaya'] = 'mˈʌʤɪmə nɪkˈIə'


class _May(HTMLParser):
    """Các khối h1-h4, p trong article, đếm như song-ngu.js; lấy phần lớp en."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chong, self.so, self.khoi = [], -1, []

    def handle_starttag(self, the, tt):
        if the in ('br', 'img', 'meta', 'link', 'input', 'hr'):
            return
        lop = (dict(tt).get('class') or '').split()
        trong = any(t == 'article' for t, _ in self.chong)
        if trong and the in ('h1', 'h2', 'h3', 'h4', 'p'):
            self.so += 1
            self.khoi.append([self.so, the, []])
        if trong and 'en' in lop and self.khoi:
            self.khoi[-1][2].append([])   # một câu
        self.chong.append((the, lop))

    def handle_endtag(self, the):
        while self.chong and self.chong.pop()[0] != the:
            pass

    def handle_data(self, chu):
        if not any('en' in l for _, l in self.chong) or not self.khoi or not self.khoi[-1][2]:
            return
        if not any(t == 'article' for t, _ in self.chong) or any(t == 'li' for t, _ in self.chong) or not any(t in ('h1', 'h2', 'h3', 'h4', 'p') for t, _ in self.chong):
            return   # ô của bảng nằm ngoài các khối, trang không đọc
        self.khoi[-1][2][-1].append((chu, any(t == 'sup' for t, _ in self.chong)))


def doan_cua(ten):
    """[(khối, thẻ, [câu])], mỗi câu là [(chữ trên trang, phần đọc)]. Chỉ những khối mà bản tiếng Việt cũng đọc."""
    may = _May()
    may.feed((DOC / f'{ten}.html').read_text('utf-8'))
    viet = {so for so, _ in json.loads((AM / f'{ten}.chu.json').read_text())}
    ra = []
    for so, the, cau in may.khoi:
        if so not in viet:
            continue
        ds = []
        for c in cau:
            day = ''.join(x for x, _ in c)
            giu = ''.join('\0' * len(x) if s else x for x, s in c)
            ds.append([(m.group(), giu[m.start():m.end()].replace('\0', '')) for m in re.finditer(r'\S+', day)])
            if len(ds[-1]) > 1 and re.fullmatch(r'\[\d+a?\]', ds[-1][-1][0]) and re.search(r'[.!?][”’)]*$', ds[-1][-2][0]):
                ds[-1][-1] = (ds[-1][-1][0], '')   # số chú thích sau dấu chấm, như tiếng Việt: không đọc
        ra.append((so, the, ds))
    return ra


def loi(cau):
    s = ' '.join(d for _, d in cau if d)
    for a, b in VIET_LAI:
        s = re.sub(a, b, s)
    s = re.sub(r'\b(\d\.\d+) (?=[A-Z])', lambda m: m[1].replace('.', ' point ') + '. ', s, count=1) if re.match(r'\d\.\d+ ', s) else s
    return s if re.search(r'[.!?…:;,][”’")]*$', s) else s + '.'


def ma(s):
    return hashlib.sha256(f'{GIONG}|{json.dumps(AM_RIENG)}|{s}'.encode()).hexdigest()[:16]


def nap():
    import numpy as np, onnxruntime as ort
    from misaki import en, espeak
    KHO.mkdir(parents=True, exist_ok=True)
    for f in ('onnx/model.onnx', f'voices/{GIONG}.bin', 'tokenizer.json'):
        if not (KHO / Path(f).name).exists():
            urllib.request.urlretrieve(GOC + f, KHO / Path(f).name)
    o = ort.SessionOptions()
    o.intra_op_num_threads = 1   # chạy song song nhiều câu
    may = ort.InferenceSession(str(KHO / 'model.onnx'), o, providers=['CPUExecutionProvider'])
    bang = json.loads((KHO / 'tokenizer.json').read_text())['model']['vocab']
    giong = np.fromfile(KHO / f'{GIONG}.bin', np.float32).reshape(-1, 1, 256)
    anh = GIONG[0] == 'b'
    g2p = en.G2P(trf=False, british=anh, fallback=espeak.EspeakFallback(british=anh))
    return may, bang, giong, g2p


def phien(s, g2p, bang):
    """(mã âm, [(chữ, vị trí mã đầu tiên)])"""
    for k, v in AM_RIENG.items():
        s = s.replace(k, f'[{k}](/{v}/)')
    am, chu = [], []
    for t in g2p(s)[1]:
        ph = t.phonemes or ''
        thieu = [c for c in ph if c not in bang]
        if thieu:
            raise SystemExit(f'Âm lạ {thieu} ở {t.text!r}')
        if re.search(r'\w', t.text):
            if not ph:
                raise SystemExit(f'Không đọc được {t.text!r}')
            chu.append((t.text, len(am)))
        am += [bang[c] for c in ph + (t.whitespace or '')]
    while am and am[-1] == bang[' ']:
        am.pop()
    return am, chu


def doc_cau(s, may, bang, giong, am, chu):
    import numpy as np
    tep = DEM / f'{ma(s)}.npz'
    if tep.exists():
        z = np.load(tep)
        return z['w'], z['t'].tolist()
    if len(am) > 509:
        raise SystemExit(f'Câu quá dài ({len(am)} âm): {s[:80]}')
    w, d = may.run(None, {'input_ids': np.array([[0, *am, 0]], np.int64), 'style': giong[len(am)],
                          'speed': np.array([1.], np.float32)})
    w, d = w[0], d[0]
    moc = np.concatenate([[0], np.cumsum(d)]) * (len(w) / d.sum())
    t = [moc[i + 1] / HZ for _, i in chu]
    # Bỏ khoảng lặng thừa hai đầu.
    noi = np.flatnonzero(np.abs(w) > .008)
    a, b = max(0, noi[0] - HZ // 50), min(len(w), noi[-1] + HZ // 12)
    w, t = w[a:b], [max(0, x - a / HZ) for x in t]
    np.savez(DEM / f'{ma(s)}.tmp.npz', w=w, t=np.array(t))
    (DEM / f'{ma(s)}.tmp.npz').replace(tep)
    return w, t


def ghep_gio(cau, chu, t):
    """Thời điểm từng chữ trên trang, ghép chữ trang với chữ mô hình đọc."""
    import difflib
    goi = lambda s: re.sub(r'[^\w]', '', s.lower())
    manh, cua = [], []
    for k, (_, d) in enumerate(cau):
        for x in re.findall(r'\w+', d):
            manh.append(goi(x)); cua.append(k)
    noi, gio = [], []
    for (c, _), x in zip(chu, t):
        for y in re.findall(r'\w+', c):
            noi.append(goi(y)); gio.append(x)
    ra = [None] * len(cau)
    for op, i, j, a, b in difflib.SequenceMatcher(None, manh, noi, autojunk=False).get_opcodes():
        for p in range(i, j):
            if b > a:
                x = gio[a + (p - i) * (b - a) // (j - i)]
                ra[cua[p]] = x if ra[cua[p]] is None else min(ra[cua[p]], x)
    truoc = 0.
    for k, x in enumerate(ra):
        if x is not None:
            ra[k] = truoc = max(truoc, x)
        elif cau[k][1]:
            ra[k] = truoc
    return ra


def dau_an(ten):
    return ma(json.dumps([[so, the, [loi(c) for c in ds]] for so, the, ds in doan_cua(ten)], ensure_ascii=False))


def lam(ten, mo_hinh):
    import numpy as np
    may, bang, giong, g2p = mo_hinh
    DEM.mkdir(parents=True, exist_ok=True)
    doan = doan_cua(ten)
    viec = [(loi(c), *phien(loi(c), g2p, bang)) for _, _, ds in doan for c in ds]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        xong = iter(list(ex.map(lambda v: doc_cau(v[0], may, bang, giong, v[1], v[2]), viec)))
    viec = iter(viec)
    manh, n, ra = [], int(.15 * HZ), []
    manh.append(np.zeros(n, np.float32))
    for so, the, ds in doan:
        gio = []
        for i, c in enumerate(ds):
            (_, _, chu), (w, t) = next(viec), next(xong)
            gio += [-1 if x is None else round((n / HZ + x) * 100) for x in ghep_gio(c, chu, t)]
            nghi = NGHI.get(the, .6) if i == len(ds) - 1 else .32
            manh += [w, np.zeros(int(nghi * HZ), np.float32)]
            n += len(w) + len(manh[-1])
        ra.append([so, gio])
    tep = AM / f'{ten}-en.m4a'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '1', '-ar', str(HZ), '-i', '-',
                    '-af', 'loudnorm=I=-17:TP=-1.5:LRA=9', '-ar', '44100', '-c:a', 'aac', '-b:a', '56k',
                    '-movflags', '+faststart', str(tep)], input=np.concatenate(manh).tobytes(), check=True)
    (AM / f'{ten}-en.chu.json').write_text('[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in ra) + '\n]\n')
    (AM / f'{ten}-en.json').write_text(json.dumps({'giong': GIONG, 'loi': dau_an(ten)}) + '\n')
    trang = DOC / f'{ten}.html'
    v = hashlib.sha256(tep.read_bytes()).hexdigest()[:10]
    trang.write_text(re.sub(r'data-am-en="[^"]*"', f'data-am-en="am-thanh/{ten}-en.m4a?v={v}"', trang.read_text('utf-8')), 'utf-8')
    print(f'{ten}: {n / HZ / 60:.1f} phút, {sum(len(t) for _, t in ra)} chữ', flush=True)


if __name__ == '__main__':
    chon = [a for a in sys.argv[1:] if not a.startswith('--')] or sorted(
        p.stem for p in DOC.glob('*.html') if 'data-am-en=' in p.read_text('utf-8'))

    def lech(t):
        g = AM / f'{t}-en.json'
        return not g.exists() or json.loads(g.read_text())['loi'] != dau_an(t)
    can = [t for t in chon if lech(t)]
    if '--thu' in sys.argv:   # chỉ phiên âm, in những câu có số và ký hiệu để soát
        _, bang, _, g2p = nap()
        for t in chon:
            for _, _, ds in doan_cua(t):
                for c in ds:
                    am, _ = phien(loi(c), g2p, bang)
                    if len(am) > 500:
                        print('QUÁ DÀI', len(am), loi(c)[:90])
                    if re.search(r"[^\w\s.,;:?!’“”'()\-]|\d", loi(c)):
                        print('·', loi(c))
        sys.exit()
    if '--kiem-tra' in sys.argv:
        print('\n'.join(f'{t}: giọng tiếng Anh lệch với bài' for t in can))
        sys.exit(bool(can))
    if can:
        mo_hinh = nap()
        for t in can:
            lam(t, mo_hinh)
