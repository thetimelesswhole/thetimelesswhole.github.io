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

    def chuong(self, t, m, to=.12, pan=0., ngan=9.):
        """Tiếng chuông ngân dài."""
        s = np.arange(int(ngan * 1.6 * SR)) / SR
        f = not_(m)
        y = sum(a * np.sin(2 * np.pi * f * k * s) * np.exp(-s * d / ngan)
                for k, a, d in ((.5, .35, 3), (1, 1, 4), (1.002, .5, 4), (2.01, .35, 6), (2.76, .14, 10), (4.1, .06, 18)))
        self.dat(t, y * np.minimum(1, s / .012) * np.minimum(1, (s[-1] - s) / .5), pan, to)

    def hop(self, t, dai, ms, to=.045):
        """Một hòa âm nền, các giọng trải từ trái sang phải."""
        for k, m in enumerate(ms):
            self.nen(t, dai, m, to * (1.5 if m < 48 else 1), (k % 3 - 1) * .5)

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



def chuong_04(b):
    """Vị trí của thời gian trong cái toàn thể: nhịp đều chỉ là một chiều, nhiều vòng khác cùng quay quanh nó."""
    for i in range(40):
        b.gay(i * 2, 74, .03 + .06 * np.sin(np.pi * i / 40) ** 2, 0, 1.6)
    for ky, m, pan in ((8, 69, -.5), (10, 65, .5), (16, 81, -.8), (20, 60, .8), (40, 86, .2)):
        for i in range(80 // ky):
            b.gay(i * ky + ky * .37, m, .13, pan, 5)
    for i, h in enumerate(((38, 53, 57, 64), (34, 53, 57, 62), (41, 53, 60, 64), (36, 52, 55, 62))):
        b.hop(i * 20 - 6, 33, h)


def chuong_05(b):
    """Không có khởi đầu, không có kết thúc: một âm cứ lên mãi mà không bao giờ tới, cuối vòng cũng là đầu vòng."""
    for he, to, pan in ((1, .1, 0), (1.5, .06, -.5), (2.25, .035, .5)):
        for k in range(8):
            p = k + T / VONG                            # quãng tám thứ k trượt dần thành quãng tám k + 1
            bac = p + np.log2(he)
            y = np.sin(2 * np.pi * 27.5 * he * 2 ** k * VONG / np.log(2) * 2 ** (T / VONG))
            b.dat(0, y * np.exp(-((bac - 2.9) / 1.35) ** 2) * np.clip(8 - p, 0, 1) * np.clip(p, 0, 1), pan, to)
    for i in range(16):
        b.gay(i * 5 + 1, 57 + (i * 7) % 24, .07, .7 * np.sin(i * 1.9), 5)


def chuong_06(b):
    """Sinh diệt và biến hóa trong cái toàn thể: vẫn bốn nốt ấy, hợp rồi tan, mỗi lần đổi thứ tự lại thành câu khác."""
    for i, tt in enumerate(((0, 1, 2, 3), (1, 0, 3, 2), (3, 2, 0, 1), (2, 3, 1, 0), (0, 2, 1, 3))):
        bon = (62, 65, 69, 72)
        for j, k in enumerate(tt):
            b.gay(i * 16 + 1 + j * .9, bon[k] + 12 * (i % 2), .17, (k - 1.5) * .35, 4)
        for j, k in enumerate(tt):                      # tan ra: các nốt thưa dần, nhẹ dần
            b.gay(i * 16 + 6 + j * (1.3 + .5 * j), bon[k] + 12, .09 / (1 + .5 * j), (1.5 - k) * .6, 5)
        b.hop(i * 16 - 5, 26, ((38, 57, 65), (43, 58, 62), (36, 55, 64), (41, 57, 60), (45, 57, 64))[i], .05)


def chuong_07(b):
    """Không Gian Riêng của một hạt vật chất: một hạt ở giữa, quầng âm tỏa đều hai phía và loãng dần."""
    for i in range(5):
        t = i * 16 + 1
        b.chuong(t, 62, .13, 0, 10)
        for j, d in enumerate((5, 7, 12, 17, 19, 24), 1):
            for dau in (-1, 1):
                if 62 + dau * d >= 45:
                    b.gay(t + j * .85, 62 + dau * d, .16 / (1 + j * .7), dau * min(.9, j * .17), 5)
    b.hop(-10, 50, (38, 50, 57), .05)
    b.hop(30, 50, (38, 50, 55, 62), .05)


def chuong_08(b):
    """Khi các Không Gian Riêng quần quyện: hai vòng nhạc dài ngắn khác nhau đan vào nhau, cùng làm nên một khối."""
    nen = ((38, 53, 57), (43, 55, 58), (36, 52, 55), (45, 57, 60))
    for i in range(80):
        manh = .5 - .5 * np.cos(2 * np.pi * i / 80)
        b.gay(i, (62, 69, 65)[i % 3] if i < 78 else 62, .05 + .06 * manh, -.6 + .5 * manh, 3)
        b.gay(i + .5, (74, 72, 69, 67)[i % 4], .09 - .04 * manh, .6 - .5 * manh, 3)
    for i, h in enumerate(nen):
        b.hop(i * 20 - 7, 34, h, .05)


def chuong_09(b):
    """Từ sự quần quyện đến cách lý giải các lực: các nốt từ trên cao và dưới sâu bị níu về một tâm, càng gần càng nhanh."""
    for i in range(5):
        t0 = i * 16
        for j in range(8):
            t = t0 + 9 * (1 - (1 - j / 8) ** 2)
            b.gay(t, (86, 84, 81, 77, 74, 72, 69, 65)[j], .05 + .012 * j, .8 * (1 - j / 8), 3)
            b.gay(t + .18, (38, 41, 45, 48, 50, 53, 55, 57)[j], .07 + .012 * j, -.8 * (1 - j / 8), 3)
        b.chuong(t0 + 9.2, 62, .15, 0, 8)
        b.hop(t0 + 4, 24, ((38, 57, 62), (34, 58, 62), (43, 55, 62), (41, 57, 62), (38, 53, 62))[i], .05)


def chuong_09a(b):
    """Đường hầm xuyên tâm Trái Đất: rơi xuống, lướt qua tâm, lên tới phía bên kia rồi lại rơi về."""
    for lech, to, pan in ((0, .13, 0), (7, .07, -.4), (12, .05, .4)):
        m = 45 + lech + 7 * np.cos(2 * np.pi * T / 40)  # cao độ đi như quãng đường của vật rơi
        pha = np.cumsum(not_(m)) / SR
        pha *= round(pha[-1]) / pha[-1]                 # tròn chu kỳ để vòng lặp liền
        b.dat(0, (np.sin(2 * np.pi * pha) + .3 * np.sin(4 * np.pi * pha)) * (.7 - .3 * np.cos(4 * np.pi * T / 40)), pan, to)
    thang = (50, 53, 57, 60, 62, 65, 69, 72, 74, 77, 81)
    for i in range(64):
        t = i * 1.25
        b.gay(t, thang[int(round(5 + 5 * np.cos(2 * np.pi * t / 40)))], .08, .7 * np.cos(2 * np.pi * t / 40), 3)


def chuong_10(b):
    """Từ Không Gian Riêng đến Thời Gian Riêng: nhịp tim và nhịp thở, hai nhịp riêng của cùng một người."""
    for i in range(64):
        b.tim(i * 1.25, .13)
    for i in range(16):
        b.hop(i * 5, 6, ((50, 57, 65), (50, 58, 65), (48, 55, 64), (45, 57, 64))[i // 4], .05)
    for i, m in enumerate((69, 72, 74, 69, 67, 70, 74, 77, 76, 72, 67, 64, 69, 64, 60, 62)):
        b.gay(i * 5 + 2, m, .14, .5 * (-1) ** i, 5)


def chuong_11(b):
    """Đồng hồ, sự kiện và người quan sát: hai đồng hồ chạy lệch nhau, chỉ gặp nhau ở những mốc chung."""
    for i in range(80):
        b.gay(i, 86 if i % 4 else 81, .035, -.7, .8)
    for i in range(76):
        b.gay(i * 80 / 76, 88 if i % 4 else 84, .03, .7, .8)
    for i in range(4):                                  # mỗi 20 giây hai nhịp lại trùng
        b.chuong(i * 20, (62, 57, 60, 55)[i], .13, 0, 11)
        b.hop(i * 20 - 4, 30, ((38, 57, 64), (41, 57, 60), (36, 55, 64), (43, 59, 62))[i], .05)
        for dt, m in ((5, 74), (6.5, 76), (9, 72), (13, 69)):
            b.gay(i * 20 + dt, m - (i == 1) * 3, .1, .3, 5)


def chuong_12(b):
    """Sự giãn nở của thời gian: câu nhạc không đổi nốt nào, chỉ khoảng cách giữa các nốt giãn ra rồi co lại."""
    cau, t = (62, 65, 69, 74, 72, 69), 0
    gian = np.array([.5 + 1.3 * np.sin(np.pi * i / 72) ** 2 for i in range(72)])
    gian *= VONG / gian.sum()
    for i, g in enumerate(gian):
        b.gay(t, cau[i % 6], .1, .55 * np.sin(i * .9), 2 + 2.5 * g)
        t += g
    for i, h in enumerate(((38, 50, 57, 65), (34, 50, 58, 65), (41, 53, 57, 64), (45, 52, 57, 64))):
        b.hop(i * 20 - 8, 36, h, .05)


def chuong_13(b):
    """Thời Khi và quan hệ giữa các Thời Gian Riêng: ba giọng đi ba nhịp, đến một khi thì cùng gặp."""
    for ky, ms, pan in ((2.5, (69, 72, 74, 76), -.7), (4, (62, 64, 67), 0), (5, (81, 79, 84, 76), .7)):
        for i in range(int(80 / ky)):
            if i * ky % 20:
                b.gay(i * ky, ms[i % len(ms)], .09, pan, 3.5)
    for i, h in enumerate(((45, 57, 64, 69), (41, 57, 60, 69), (38, 57, 62, 69), (43, 55, 62, 71))):
        for m in h[1:]:
            b.chuong(i * 20, m, .07, 0, 10)
        b.hop(i * 20 - 5, 32, h, .045)


def chuong_14(b):
    """Gút Võng và những ràng buộc của cá thể: nhiều đường tụ vào một gút, qua gút lại rẽ ra những lối khác nhau."""
    gut = ((38, 57, 62, 65), (43, 58, 62, 67), (36, 55, 64, 67), (45, 57, 64, 69))
    for i, h in enumerate(gut):
        t = i * 20 + 10
        for d in range(4):                              # bốn đường đến, bốn đường đi
            dich = h[d % 3 + 1]
            for j in range(5):
                xa = (5 - j) * (1, -1, 2, -2)[d]
                b.gay(t - (5 - j) * 1.2 + d * .15, dich + (0, 3, 5, 7, 10, 12)[abs(xa) % 6] * (1 if xa > 0 else -1), .05 + .01 * j, (d - 1.5) * .5 * (5 - j) / 5, 2.5)
            for j in range(1, 4):
                b.gay(t + j * (.9 + .35 * d), gut[(i + 1) % 4][1 + (d + j) % 3] + 12 * (d % 2), .07 / j ** .5, (d - 1.5) * .2 * j, 4)
        for m in h:
            b.chuong(t, m, .06, 0, 7)
        b.hop(t - 12, 32, h, .035)


def chuong_15(b):
    """Lịch sử vũ trụ trong cái toàn thể phi thời gian: nền sâu rất lâu đời, những đốm sáng xa đến muộn dần."""
    b.hop(-5, 50, (26, 38, 45), .07)
    b.hop(35, 50, (26, 38, 43), .07)
    b.hop(10, 45, (57, 62, 66), .04)
    b.hop(50, 45, (55, 59, 66), .04)
    nen = (74, 76, 78, 81, 83, 86, 88, 90, 93)
    for i in range(44):
        t = 80 * ((i + .5) / 44) + b.rng.uniform(-.6, .6)
        b.gay(t, nen[b.rng.integers(9)], b.rng.uniform(.02, .07), b.rng.uniform(-.95, .95), 6)
    for i, m in enumerate((62, 66, 69, 64, 59, 62, 57, 62)):
        b.chuong(i * 10 + 3, m, .07, .4 * (-1) ** i, 9)


def chuong_16(b):
    """Sự sống và khả năng hình thành ý thức: một mầm hai nốt lớn dần thành cành, mỗi vòng thêm một nhánh mới."""
    canh = (62, 69, 66, 74, 71, 76, 78, 81)
    for i in range(10):
        so = min(8, 2 + i) if i < 8 else 11 - i + 2
        for j in range(so):
            b.gay(i * 8 + j * 7.2 / max(so, 4), canh[j], .13 - .006 * so, .7 * np.sin(j * 1.4), 3.5)
    for i, h in enumerate(((38, 54, 57, 62), (43, 54, 59, 62), (40, 55, 59, 64), (45, 52, 57, 64))):
        b.hop(i * 20 - 6, 33, h, .05)


def chuong_16a(b):
    """ADN và dấu vết của thông tin: hai mạch xoắn vào nhau, nốt bên này luôn đi với một nốt ghép đôi bên kia."""
    not4 = {'A': 62, 'T': 69, 'G': 65, 'C': 72}
    doi = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
    for i, c in enumerate('TTAGGG' * 13 + 'TT'):        # đoạn lặp TTAGGG ở đầu mút nhiễm sắc thể người
        xoay = np.sin(2 * np.pi * i / 20)
        b.gay(i, not4[c], .1, .75 * xoay, 3)
        b.gay(i + .5, not4[doi[c]] + 12, .06, -.75 * xoay, 3)
    for i, h in enumerate(((38, 50, 57), (41, 53, 57), (34, 50, 58), (36, 52, 55))):
        b.hop(i * 20 - 7, 34, h, .055)


def chuong_16b(b):
    """Bản chất của thông tin: một câu được truyền đi, đổi tiếng, đổi tầng mà người nghe vẫn nhận ra."""
    cau = ((0, 0), (.8, 7), (1.2, 5), (2.4, 10), (3.2, 7))
    for i, (goc, kieu) in enumerate(((62, 0), (74, 0), (50, 0), (62, 1), (74, 2), (62, 2), (50, 1), (62, 0))):
        for dt, m in cau:
            t = i * 10 + 1 + dt * 1.25
            if kieu == 0:
                b.gay(t, goc + m, .16, -.4, 4)
            elif kieu == 1:
                b.chuong(t, goc + m, .08, .4, 6)
            else:
                b.nen(t - .6, 3.2, goc + m, .06, 0)
            b.gay(t + 5, goc + m, .04, .7, 4)           # dấu vết còn lại
    for i, h in enumerate(((38, 57, 62), (43, 58, 62), (34, 53, 62), (36, 55, 60))):
        b.hop(i * 20 - 7, 34, h, .05)


def chuong_17(b):
    """Linh cảm, điềm báo và dự cảm: mỗi nốt đều thoáng nghe trước, rất khẽ, rồi mới thật sự đến."""
    for i, m in enumerate((74, 69, 77, 72, 65, 70, 76, 69, 74, 62)):
        t = i * 8 + 5
        b.gay(t - 4, m + 12, .025, -.8 * (-1) ** i, 4)
        b.gay(t - 2.2, m, .04, .5 * (-1) ** i, 3)
        s = np.arange(int(3 * SR)) / SR                 # tiếng dâng ngược, tắt đúng lúc nốt vang lên
        b.dat(t - 3, np.sin(2 * np.pi * not_(m) * s) * (s / 3) ** 3 * np.minimum(1, (3 - s) / .05), 0, .07)
        b.chuong(t, m, .12, 0, 7)
    for i, h in enumerate(((38, 53, 57, 64), (34, 53, 57, 62), (43, 53, 58, 62), (45, 52, 55, 61))):
        b.hop(i * 20 - 6, 33, h, .045)


def chuong_18(b):
    """Trực chỉ nhân tâm, kiến tánh thành Phật: tiếng chuông, hơi thở chậm và khoảng lặng ở giữa."""
    for i, m in enumerate((50, 50, 57, 50)):
        b.chuong(i * 20, m, .24, 0, 17)
        b.chuong(i * 20 + .05, m + 12, .06, 0, 12)
    for i in range(8):
        b.hop(i * 10 + 1.5, 9, ((38, 50, 57), (38, 50, 55))[i % 2], .055)
    for t, m in ((12, 74), (14, 69), (33, 67), (52, 76), (54, 74), (73, 69)):
        b.gay(t, m, .07, .2, 7)


def chuong_19(b):
    """Giới hạn của ngôn từ và tư duy: câu nào cũng bỏ lửng, chỗ câu dừng lại là chỗ cái nền vẫn ngân."""
    for i, cau in enumerate(((69, 72, 74, 76), (69, 72, 74), (77, 76, 72), (69, 72), (69,))):
        for j, m in enumerate(cau):
            b.gay(i * 16 + 2 + j * (1 + .25 * j), m, .17 / (1 + .45 * j), -.3 + .2 * j, 4.5)
        b.hop(i * 16 - 2, 27, ((45, 57, 62, 64), (41, 55, 60, 64), (43, 57, 62, 64), (38, 55, 60, 64), (38, 57, 62, 64))[i], .05)


def ket_luan(b):
    """Kết luận: cái chạm của Chương 1, câu nhạc của Chương 2 và âm gốc của Chương 3 trở về trong nhau."""
    for i in range(10):
        b.tim(i * 8, .15)
        k = (4, 6, 8, 5, 9, 6, 8, 10, 6, 4)[i]
        b.nen(i * 8 - 4, 18, 26 + 12 * np.log2(k), .05, .6 * (-1) ** i, (1, .2, .05))
    b.hop(-10, 50, (26, 38, 45), .06)
    b.hop(30, 50, (26, 38, 45), .06)
    for i in range(4):
        b.gay(i * 20 + 1, 81, .15)
        for j, m in enumerate((69, 74, 66, 62)):
            b.gay(i * 20 + 2.2 + j * .7, m, .1, (-1) ** j * .6, 5)
        for dt, m in ((9, 74), (10.2, 78), (11.4, 76), (13.4, 69 if i < 3 else 74)):
            b.gay(i * 20 + dt, m, .14, -.2, 5)


BAI = {ham.__name__.replace('_', '-'): ham for ham in (
    chuong_01, chuong_02, chuong_03, chuong_04, chuong_05, chuong_06, chuong_07, chuong_08, chuong_09, chuong_09a, chuong_10, chuong_11,
    chuong_12, chuong_13, chuong_14, chuong_15, chuong_16, chuong_16a, chuong_16b, chuong_17, chuong_18, chuong_19, ket_luan)}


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
