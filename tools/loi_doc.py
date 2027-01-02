"""Rút lời đọc từ trang chương: đúng những đoạn người nghe cần, bỏ số chú thích,
nguồn trong ngoặc, hình, bảng và danh mục tài liệu. Chỉ dùng thư viện chuẩn."""
import re
from html.parser import HTMLParser

DON = {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'wbr', 'col'}
KHOI = {'h1', 'h2', 'h3', 'h4', 'p'}
BO_LOP = {'so', 'nhan', 'trang'}


class _May(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chong, self.doan, self.mo, self.het, self.so = [], [], None, False, -1

    def handle_starttag(self, the, tt):
        if the in DON:
            if self.mo and the == 'br':
                self.mo['chu'].append(' ')
            return
        tt = dict(tt)
        lop = set((tt.get('class') or '').split())
        self.chong.append((the, lop, tt))
        cha = [t for t, _, _ in self.chong[:-1]]
        if the in KHOI and 'article' in cha:
            self.so += 1   # thứ tự khối trên trang, doc.js đếm y như vậy
        if self.mo is None and the in KHOI and 'article' in cha:
            trong = cha[cha.index('article') + 1:]
            if the == 'h1' or not trong or (the == 'p' and trong == ['blockquote']):
                self.mo = {'the': the, 'lop': lop, 'chu': [], 'nhan': '', 'sau': len(self.chong),
                           'link': False, 'so': self.so, 'tho': [], 'an': 'hidden' in tt}
        if self.mo and the == 'a':
            self.mo['link'] = True

    def handle_endtag(self, the):
        if the in DON or the not in [t for t, _, _ in self.chong]:
            return
        while self.chong:
            if self.mo and len(self.chong) == self.mo['sau']:
                self._dong()
            if self.chong.pop()[0] == the:
                break

    def handle_data(self, chu):
        if not self.mo or any(t == 'button' or 'en' in lop for t, lop, _ in self.chong):
            return   # lớp en: bản dịch tiếng Anh, xem tools/tieng_anh.py
        truoc = len(self.mo['chu'])
        self._giu(chu)
        self.mo['tho'].append((chu, len(self.mo['chu']) > truoc))

    def _giu(self, chu):
        trong = self.chong[self.mo['sau']:]
        if any('nhan' in lop for _, lop, _ in trong):
            self.mo['nhan'] += chu
            return
        for the, lop, tt in trong:
            if the == 'sup' and re.search(r'\bref-|href="#', str(tt)) or lop & BO_LOP or tt.get('aria-hidden') == 'true':
                return
        if any(t == 'sup' for t, _, _ in trong):
            if any(t == 'a' for t, _, _ in trong):
                return
            self.mo['chu'].append('^' + chu)
            return
        # Nguồn đặt trong ngoặc thì bỏ, liên kết nằm trong câu văn thì giữ.
        if any(t == 'a' for t, _, _ in trong) and re.search(r'[;(]\s*$', ''.join(self.mo['chu'])):
            return
        self.mo['chu'].append(chu)

    def _dong(self):
        m, self.mo = self.mo, None
        if re.match(r'(TƯ LIỆU /|TÀI LIỆU ĐỐI CHIẾU)', m['nhan'].strip()):
            self.het = True
        if self.het or m['an'] or m['lop'] & {'video', 'tl'}:
            return
        if m['lop'] & {'nhan-dong', 'phu'} and m['link']:
            return
        chu = _don(''.join(m['chu']))
        if chu:
            self.doan.append((m['the'], chu, ' '.join(sorted(m['lop'])), m['so'], _tu(m['tho'])))


def _tu(tho):
    """Từng chữ nhìn thấy trên trang, kèm phần được đọc của chữ ấy ('' nếu không đọc)."""
    day = ''.join(c for c, _ in tho)
    giu = ''.join(c if g else '\0' * len(c) for c, g in tho)
    return [(m.group(), giu[m.start():m.end()].replace('\0', '')) for m in re.finditer(r'\S+', day)]


def _don(s):
    s = re.sub(r'\s*\([;,\s]*\)', '', s)
    # "Với [12]", "ở mục II.C của [12]": số tài liệu là một phần của câu, phải đọc lên.
    s = re.sub(r'\b(với|của|ở|theo|trong|từ|tại|và) \[(\d+)[a-z]?\]', r'\1 tài liệu \2', s, flags=re.I)
    s = re.sub(r'\s*\[\d+[a-z]?(?:[, –-]+\d+[a-z]?)*\]', '', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip()


def rut(html):
    """[(thẻ, chữ, lớp)] theo thứ tự trên trang."""
    return [d[:3] for d in rut_chu(html)]


def rut_chu(html):
    """[(thẻ, chữ, lớp, thứ tự khối, [(chữ trên trang, phần được đọc)])]"""
    may = _May()
    may.feed(html)
    return may.doan


# Ký hiệu và công thức: viết ra đúng cách người Việt đọc.
CACH_DOC = [
    ('R = √(GM/g*)', 'R bằng căn bậc hai của G M trên g sao'),
    ('π√(R³/GM)', 'pi nhân căn bậc hai của R lập phương trên G M'),
    ('g = −∇Φ', 'g bằng trừ gradient của phi'),
    ('Φ(r) = −GM(3R² − r²)/(2R³)', 'phi của r bằng trừ G M, nhân với ba R lớn bình phương trừ r nhỏ bình phương, chia cho hai R lớn lập phương'),
    ('Φ = −3GM/(2R)', 'phi bằng trừ ba G M trên hai R'),
    ('Φ = −GM/R', 'phi bằng trừ G M trên R'),
    ('GM/(2R)', 'G M trên hai R'),
    ('[Φ(r) − Φ(R)]/c²', 'hiệu của phi tại r nhỏ và phi tại R lớn, chia cho c bình phương'),
    ('−GMx/R³', 'trừ G M x trên R lập phương'),
    ('−GM/R', 'trừ G M trên R'),
    ('GMm/r²', 'G M m trên r bình phương'),
    ('m/(3M)', 'm nhỏ trên ba M lớn'),
    ('m²c⁴ + p²c²', 'm bình phương c mũ bốn cộng p bình phương c bình phương'),
    ('2GM/(rc²)', 'hai G M trên r c bình phương'),
    ('c²(Δt)² − (Δx)² = 0', 'c bình phương nhân đen ta t bình phương, trừ đen ta x bình phương, bằng không'),
    ('1/(1 + z)', 'một trên một cộng z'), ('F/(1 + z)', 'F trên một cộng z'), ('G/(1 + z)', 'G trên một cộng z'),
    ('(1 + z) mũ b', 'một cộng z, tất cả mũ b'), ('(1 + z)', 'một cộng z'),
    ('η(Ti,Pt) = [−1,5 ± 2,3 (thống kê) ± 1,5 (hệ thống)] × 10⁻¹⁵',
     'ê ta của titan và platin bằng âm 1,5, cộng trừ 2,3 về thống kê, cộng trừ 1,5 về hệ thống, tất cả nhân mười mũ trừ mười lăm'),
    ('A sin(θ + φ)', 'A sin của tổng thê ta cộng phi'),
    ('2A |cos(φ/2)|', 'hai A nhân giá trị tuyệt đối của cos phi trên hai'),
    ('1/(√2 nσ)', 'một trên tích của căn hai, n và xích ma'),
    ('kT ln 2', 'k T nhân lốc nê pe của hai'), ('R ln 2', 'R nhân lốc nê pe của hai'),
    ('ln 2', 'lốc nê pe của hai'),
    ('M87*', 'M 87 sao'), ('J2000', 'J hai nghìn'), ('Φ', 'phi'),
    ('C₂H₆O', 'C hai H sáu O'), ('GW150914', 'G W 15 09 14'), ('IMGC-02', 'I M G C không hai'),
    ('m²/s²', 'mét bình phương trên giây bình phương'),
    ('LIGO–Virgo', 'Li gô và Virgo'), ('CRISPR–Cas', 'crít pơ cát'),
    ('0,000000000001', 'một phần nghìn tỉ'),
    ('511 keV', '511 ki lô electron vôn'),
]
# Tên viết tắt đọc theo thói quen quốc tế hoặc đọc đầy đủ.
TEN = {
    'KTGR': 'Không Thời Gian Riêng', 'KGR': 'Không Gian Riêng', 'TGR': 'Thời Gian Riêng',
    'LIGO': 'Li gô', 'NIST': 'nít', 'JILA': 'Gi la', 'JPL': 'Gi Pi Eo', 'DE421': 'D E 421',
    'MICROSCOPE': 'Mai crô xcốp', 'GRAVITY': 'Gra vi ty', 'GRACE': 'Grây', 'DART': 'Đát',
    'PREM': 'P R E M', 'BACON': 'Bây cơn', 'ARIC': 'A ríc', 'PET': 'pét', 'BAO': 'B A O',
    'AU': 'đơn vị thiên văn', 'MN': 'Trung Bộ Kinh số', 'SN': 'Tương Ưng Bộ Kinh số',
}


def cach_doc(s):
    """Lời đọc của một đoạn. Chỉ đổi cách đọc ký hiệu, không đổi câu chữ trên trang."""
    for viet, doc in CACH_DOC:
        s = s.replace(viet, doc)
    s = re.sub(r'\s*\((?:KTGR|KGR|TGR|AU|ns|µs)\)', '', s)
    s = re.sub(r'\b(' + '|'.join(TEN) + r')\b', lambda m: TEN[m.group()], s)
    # Mốc trong phim: "phút 01:21" đọc là "1 phút 21 giây", "00:53" đọc là "53 giây".
    s = re.sub(r'(?:\bphút )?\b0?(\d+):0?(\d+)\b',
               lambda m: (m[1] + ' phút ' if m[1] != '0' else '') + m[2] + ' giây', s)
    s = re.sub(r'\b0,(\d+) m\b(?!/)', r'0,\1 mét', s)
    s = re.sub(r'(^|\s)[·/]\s', r'\1', re.sub(r'(?<=\S) [·/] ', '. ', s))  # dấu chấm giữa là chỗ nghỉ
    s = re.sub(r'([.!?])\.(?= |$)', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip()
