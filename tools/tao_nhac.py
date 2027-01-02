"""Nhạc nền riêng cho từng chương, tổng hợp hoàn toàn bằng phép tính, không dùng mẫu thu của ai.

Cài: pip install numpy, có ffmpeg. Chạy: python tools/tao_nhac.py [chuong-01 ...]
Mỗi hàm trong BAI là một bản. Bản nhạc dài VONG giây và khép kín: mọi âm ngân quá cuối vòng thì
vang tiếp ở đầu vòng. Tệp ghi thêm DU giây nối tiếp để trang phát lặp từ 0,5 đến 0,5 + VONG mà không hở.
Lệnh cũng gắn nút nhạc vào trang chương. Cùng giọng Rê với "Âm vang vũ trụ" ở trang chủ.
"""
import re, subprocess, sys, zlib
from pathlib import Path
import numpy as np

GOC = Path(__file__).resolve().parent.parent
SR, VONG, DU = 48000, 80, 2
N = SR * VONG
T = np.arange(N) / SR
not_ = lambda m: 440 * 2 ** ((m - 69) / 12)   # số nốt MIDI sang tần số


class Ban:
    def __init__(self, ten):
        self.x, self.rng = np.zeros((2, N)), np.random.default_rng(zlib.crc32(ten.encode()))

    def dat(self, t, y, pan=0., to=1.):
        """Đặt âm y vào giây t, phần quá cuối vòng quay về đầu."""
        i = (int(t * SR) + np.arange(len(y))) % N
        g = (pan + 1) * np.pi / 4
        self.x[0][i] += y * np.cos(g) * to
        self.x[1][i] += y * np.sin(g) * to

    def gay(self, t, m, to=.2, pan=0., ngan=3.5):
        """Tiếng gảy mềm, gần kalimba."""
        s = np.arange(int(ngan * 2.2 * SR)) / SR
        f = not_(m)
        y = sum(a * np.sin(2 * np.pi * f * k * s) * np.exp(-s * d / ngan)
                for k, a, d in ((1, 1, 3), (2, .22, 5), (3.01, .1, 9), (5.4, .05, 22)))
        self.dat(t, y * np.minimum(1, s / .006) * np.minimum(1, (s[-1] - s) / .3), pan, to)

    def nen(self, t, dai, m, to=.06, pan=0., am=(1, .5, .28, .14, .07)):
        """Tiếng nền ngân dài, dâng lên rồi lặng xuống, hai giọng lệch nhau một chút cho ấm."""
        s = np.arange(int(dai * SR)) / SR
        bao = np.sin(np.pi * s / dai) ** 1.5
        for dau in (-1, 1):
            f = not_(m) * 2 ** (dau * self.rng.uniform(2, 5) / 1200)
            y = sum(a * np.sin(2 * np.pi * f * k * s + self.rng.uniform(0, 6.28)) for k, a in enumerate(am, 1))
            self.dat(t, y * bao, np.clip(pan + dau * .45, -1, 1), to)

    def tim(self, t, to=.25):
        """Nhịp trầm, mềm như tiếng tim."""
        for tre, a in ((0, 1), (.3, .6)):
            s = np.arange(int(.5 * SR)) / SR
            y = np.sin(2 * np.pi * (52 * s + 1.3 * (1 - np.exp(-s * 22)))) * np.exp(-s * 11) * np.minimum(1, s / .012)
            self.dat(t + tre, y * np.minimum(1, (.5 - s) / .05), 0, to * a)

    def xong(self, vang=4., uot=.55):
        """Độ vang khép kín theo vòng, rồi chỉnh độ lớn bằng bản ở trang chủ."""
        f = np.fft.rfftfreq(N, 1 / SR)
        ra = []
        for c in self.x:
            h = self.rng.standard_normal(N) * np.exp(-T * 6.9 / vang) * np.minimum(1, T / .02)
            H = np.fft.rfft(h)
            H *= 1 / np.sqrt(1 + (f / 2600) ** 4) * (f / 120) / np.sqrt(1 + (f / 120) ** 2) / np.sqrt((h ** 2).sum())
            X = np.fft.rfft(c)
            ra.append(np.fft.irfft(X * (1 - uot) + X * H * uot, N))
        y = np.array(ra)
        y *= 10 ** (-20 / 20) / np.sqrt((y ** 2).mean())
        y = np.tanh(y / .8) * .8
        return y.T


def chuong_01(b):
    """Từ cơ thể con người đến vũ trụ: một hạt sạn chạm, cả cơ thể đáp lại, vòng đáp lan rộng dần ra."""
    for i in range(20):
        b.tim(i * 4, .2)
    lan = [[], [69], [69, 65], [69, 65, 74], [62, 69, 77], [57, 65, 74, 81], [50, 62, 69, 76, 84], [57, 69, 76, 81]]
    for i, dap in enumerate(lan):                     # cái chạm luôn là một nốt La, lời đáp mỗi lần một xa
        t = i * 10 + 2
        b.gay(t, 81, .2)
        for j, m in enumerate(dap):
            b.gay(t + .9 + j * (.55 + .08 * i), m, .15 * .93 ** j, (-1) ** j * min(.85, .2 + .09 * i), 4.5)
    for t, d, ms in ((0, 32, (38, 50)), (18, 34, (45, 53, 57)), (38, 36, (43, 55, 62, 65)), (54, 36, (38, 57, 64, 69))):
        for k, m in enumerate(ms):
            b.nen(t, d, m, .05 if m > 48 else .075, (k % 3 - 1) * .5)


def chuong_02(b):
    """Tính tương đối của cá thể: một câu nhạc không hề đổi, nhưng nền đổi thì nghe ra một ý khác."""
    hoa = [(38, 54, 57, 62), (35, 50, 54, 62), (43, 55, 59, 62), (40, 52, 59, 67)]   # Rê, Si thứ, Sol, Mi thứ
    for i, hop in enumerate(hoa):
        for k, m in enumerate(hop):                   # các nền gối lên nhau, không có đường ranh
            b.nen(i * 20 - 7 + 80 * (i == 0), 34, m, .045 if m > 48 else .07, (k % 3 - 1) * .55)
        for lap in (0, 10):
            for dt, m in ((2, 74), (3.2, 78), (4.4, 76), (6.4, 69)):
                b.gay(i * 20 + lap + dt, m, .17 if not lap else .11, -.25 if not lap else .45, 4)


def chuong_03(b):
    """Tính duy nhất của cái toàn thể: mọi giọng đều là họa âm của một âm gốc, tách ra rồi tan vào nhau."""
    goc = not_(26)
    s = 2 * np.pi * T / VONG
    for k in range(1, 17):
        f = round(goc * k * VONG) / VONG              # tròn số chu kỳ để vòng lặp liền
        song = (.5 - .5 * np.cos(s * (1 + k % 3) + k * 2.4)) ** 2 if k > 2 else .75 + .25 * np.cos(s)
        pan = .75 * np.sin(s * (1 + k % 2) + k * 1.7)
        y = np.sin(2 * np.pi * f * T + k) * song * .2 / k ** .75
        g = (pan + 1) * np.pi / 4
        b.x[0] += y * np.cos(g)
        b.x[1] += y * np.sin(g)
    for i in range(10):                               # vài giọng riêng nổi lên trong cùng chuỗi họa âm
        k = (8, 12, 10, 9, 16, 12, 15, 10, 12, 8)[i]
        b.gay(i * 8 + 3, 69 + 12 * np.log2(goc * k / 440), .1, .6 * (-1) ** i, 6)


BAI = {'chuong-01': chuong_01, 'chuong-02': chuong_02, 'chuong-03': chuong_03}


def gan(ten):
    """Gắn nút nhạc vào trang chương nếu chưa có."""
    tep = GOC / 'doc' / f'{ten}.html'
    s = tep.read_text('utf-8')
    if 'ttw-music' in s:
        return
    mau = re.search(r'<button type="button" class="ttw-music".*?</button>', (GOC / 'doc/mo-dau.html').read_text('utf-8'), re.S)[0]
    nut = re.sub(r'\n\s*', '', mau).replace('hidden>', f'data-nhac="/assets/nhac/{ten}.mp3" data-vong="{VONG}" hidden>', 1)
    for cu, moi in (('William</a>\n', f'William</a>\n{nut}\n'),
                    ('<script src="song-ngu.js?v=2" defer></script>',
                     '<link rel="stylesheet" href="/assets/nhac-nen.css?v=2">\n<script src="song-ngu.js?v=3" defer></script>\n<script src="/assets/nhac-nen.js?v=3" defer></script>')):
        assert s.count(cu) == 1, (ten, cu)
        s = s.replace(cu, moi)
    tep.write_text(s, 'utf-8')


if __name__ == '__main__':
    (GOC / 'assets/nhac').mkdir(exist_ok=True)
    for ten in sys.argv[1:] or BAI:
        b = Ban(ten)
        BAI[ten](b)
        y = b.xong()
        y = np.concatenate([y, y[:SR * DU]]).astype('<f4')
        tua = BAI[ten].__doc__.split(':')[0]
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', '128k',
                        '-metadata', f'title={tua}', '-metadata', 'album=Cái Toàn Thể Phi Thời Gian', '-metadata', 'genre=Ambient',
                        str(GOC / 'assets/nhac' / f'{ten}.mp3')], input=y.tobytes(), check=True)
        gan(ten)
        print(ten, tua)
