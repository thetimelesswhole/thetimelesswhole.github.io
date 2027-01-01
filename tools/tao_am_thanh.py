"""Tạo âm thanh đọc cho các chương bằng VieNeu-TTS v3 Turbo (Apache 2.0, chạy tại chỗ, miễn phí).

    pip install vieneu==3.9.2        # cần thêm ffmpeg
    python tools/tao_am_thanh.py               # mọi chương có chữ thay đổi
    python tools/tao_am_thanh.py chuong-03     # một chương
    python tools/tao_am_thanh.py --chu         # chỉ tính lại thời điểm từng chữ
    python tools/tao_am_thanh.py --kiem-tra    # chỉ xem đoạn nào đã lệch với bài

Chỉ đoạn nào đổi chữ mới được đọc lại. Các đoạn còn lại cắt từ tệp đang có.
"""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from loi_doc import cach_doc, rut, rut_chu

GOC = Path(__file__).resolve().parent.parent
DOC, AM = GOC / 'doc', GOC / 'doc' / 'am-thanh'
GIONG = os.environ.get('GIONG', 'Mai Anh')
HZ = 48000
DEM = Path(tempfile.gettempdir()) / 'doc-am-thanh'
NGHI = {'h1': 1.1, 'h2': .9, 'h3': .8, 'h4': .7, 'p': .55}   # giây nghỉ sau mỗi đoạn


def doan_cua(ten):
    return [(the, cach_doc(chu)) for the, chu, _ in rut((DOC / f'{ten}.html').read_text('utf-8'))]


def ma(chu):
    return hashlib.sha256(f'{GIONG}|{chu}'.encode()).hexdigest()[:16]


def doc_tep(tep):
    import numpy as np
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', tep, '-f', 'f32le', '-ac', '1', '-ar', str(HZ), '-'],
                       check=True, capture_output=True).stdout
    return np.frombuffer(b, dtype=np.float32)


def dat_nut(ten, phien_ban):
    """Ghi địa chỉ âm thanh vào nút Nghe; phiên bản đổi để điện thoại không giữ tệp cũ."""
    tep = DOC / f'{ten}.html'
    cu = tep.read_text('utf-8')
    moi = re.sub(r'data-am="[^"]*"', f'data-am="am-thanh/{ten}.m4a?v={phien_ban}"', cu)
    if moi != cu:
        tep.write_text(moi, 'utf-8')


def lam(ten, may):
    import numpy as np
    doan = doan_cua(ten)
    ghi = AM / f'{ten}.json'
    cu = {m: (a, b) for m, a, b in json.loads(ghi.read_text())} if ghi.exists() else {}
    song_cu = doc_tep(AM / f'{ten}.m4a') if cu and (AM / f'{ten}.m4a').exists() else None
    manh, moc, n, moi = [], [], 0, 0
    for the, chu in doan:
        m = ma(chu)
        if song_cu is not None and m in cu:
            a, b = cu[m]
            w = song_cu[round(a * HZ):round(b * HZ)]
        else:
            tam = DEM / f'{m}.npy'   # đệm từng đoạn: bị ngắt giữa chừng thì chạy lại là đi tiếp
            if not tam.exists():
                w = np.asarray(may().infer(chu, voice=GIONG), dtype=np.float32)
                DEM.mkdir(parents=True, exist_ok=True)
                np.save(DEM / f'{m}.tmp.npy', w)
                (DEM / f'{m}.tmp.npy').replace(tam)
            w = np.load(tam)
            moi += 1
        manh += [w, np.zeros(int(NGHI[the] * HZ), np.float32)]
        moc.append([m, round(n / HZ, 3), round((n + len(w)) / HZ, 3)])
        n += len(manh[-2]) + len(manh[-1])
    AM.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tam:
        ra = Path(tam) / 'ra.m4a'
        # loudnorm: mọi chương nghe to như nhau. faststart: nghe ngay khi chưa tải xong.
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ac', '1', '-ar', str(HZ), '-i', '-',
                        '-af', 'loudnorm=I=-17:TP=-1.5:LRA=9', '-ar', '44100', '-c:a', 'aac', '-b:a', '56k',
                        '-movflags', '+faststart', str(ra)], input=np.concatenate(manh).tobytes(), check=True)
        du = ra.read_bytes()
    (AM / f'{ten}.m4a').write_bytes(du)
    ghi.write_text('[\n' + ',\n'.join(json.dumps(x) for x in moc) + '\n]\n')
    dat_nut(ten, hashlib.sha256(du).hexdigest()[:10])
    print(f'{ten}: đọc mới {moi}/{len(doan)} đoạn, {n / HZ / 60:.1f} phút', flush=True)


def khoi(ten):
    return rut_chu((DOC / f'{ten}.html').read_text('utf-8'))


def lam_chu(ten):
    """Ghi thời điểm từng chữ, tính từ tệp âm thanh: [[thứ tự khối, [phần trăm giây hoặc -1]]]."""
    from chu_chay import thoi_diem
    from sea_g2p import Normalizer
    chuan, song, ra = Normalizer(), doc_tep(AM / f'{ten}.m4a'), []
    moc = json.loads((AM / f'{ten}.json').read_text())
    for (_, chu, _, so, tu), (_, a, b) in zip(khoi(ten), moc, strict=True):
        t = thoi_diem(tu, chuan.normalize(cach_doc(chu)), song[round(a * HZ):round(b * HZ)], HZ)
        ra.append([so, [-1 if x is None else round((a + x) * 100) for x in t]])
    (AM / f'{ten}.chu.json').write_text('[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in ra) + '\n]\n')
    print(f'{ten}: {sum(len(t) for _, t in ra)} chữ', flush=True)


def lech_chu(ten):
    ghi = AM / f'{ten}.chu.json'
    co = [[so, len(t)] for so, t in json.loads(ghi.read_text())] if ghi.exists() else []
    return co != [[so, len(tu)] for _, _, _, so, tu in khoi(ten)]


def lech(ten):
    """Số đoạn trên trang chưa có trong tệp âm thanh, hoặc đã bị bỏ khỏi trang."""
    ghi = AM / f'{ten}.json'
    co = [m for m, *_ in json.loads(ghi.read_text())] if ghi.exists() else []
    can = [ma(c) for _, c in doan_cua(ten)]
    return 0 if co == can else max(1, len(set(can) ^ set(co)))


if __name__ == '__main__':
    chon = [a for a in sys.argv[1:] if not a.startswith('--')]
    chon = chon or sorted(p.stem for p in DOC.glob('*.html') if p.stem != 'index')
    can = [t for t in chon if lech(t)]
    if '--kiem-tra' in sys.argv:
        for t in can:
            print(t, lech(t), 'đoạn lệch')
        chu = [t for t in chon if t not in can and lech_chu(t)]
        for t in chu:
            print(t, 'lệch bóng chạy theo chữ')
        sys.exit(bool(can or chu))
    _may = []

    def may():
        if not _may:
            from vieneu import Vieneu
            _may.append(Vieneu(threads=int(os.environ.get('LUONG', 0))))
        return _may[0]

    for t in can:
        lam(t, may)
    for t in chon:
        if t in can or lech_chu(t) or '--chu' in sys.argv:
            lam_chu(t)
