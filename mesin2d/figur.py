"""Karakter 2D yang bisa diatur pembeli: 4 gaya dasar, 4 tokoh, 5 rambut, 3 mata, ukuran, dan warna.
Satu kerangka untuk semua pilihan, jadi setiap ekspresi dan aksi otomatis tersedia di semua gaya."""
import math

import cairocffi as cairo

import boneka
from bagian import gambar_bagian, rapikan_bagian, uraikan

INK = (0.17, 0.17, 0.16)
WHITE = (1, 1, 1)
PINK = (0.85, 0.35, 0.19)
GAYA = {  # kepala, tinggi, lebar, garis
    'mini': (46, 32, 30, 0), 'datar': (30, 62, 24, 0), 'kertas': (36, 48, 28, 0), 'coret': (32, 56, 20, 2)}
TOKOH = ('orang', 'kucing', 'beruang', 'kelinci', 'polos')  # polos = muka hewan tanpa telinga dan ekor, dasar untuk dirakit
RAMBUT = ('pendek', 'panjang', 'hijab', 'topi', 'botak')
MATA = ('titik', 'bulat', 'senyum')
MOTIF = ('polos', 'garis', 'belang', 'bintik', 'kotak')
BATAS = {'kepala': (20, 58), 'tinggi': (30, 84), 'lebar': (16, 40), 'garis': (0, 5)}
WARNA = {'kulit': '#e0a878', 'baju': '#1d9e75', 'celana': '#3c3489', 'helai': '#444444'}
EXPRESSIONS = ('happy', 'shock', 'panic', 'sleepy', 'angry', 'sad', 'smug', 'cry', 'love', 'confused')
ACTIONS = ('sit', 'idle', 'talk', 'walk', 'run', 'jump', 'fall', 'facepalm', 'shrug', 'point', 'dance', 'sleep',
           'shiver', 'type', 'celebrate')


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def rapikan(c):
    """Setelan pembeli -> setelan lengkap dan aman. Yang kosong atau di luar batas diganti nilai bawaan."""
    c = c if isinstance(c, dict) else {}
    g = c.get('gaya') if c.get('gaya') in GAYA else 'mini'
    o = {'gaya': g, 'tokoh': c.get('tokoh') if c.get('tokoh') in TOKOH else 'orang',
         'rambut': c.get('rambut') if c.get('rambut') in RAMBUT else 'pendek',
         'mata': c.get('mata') if c.get('mata') in MATA else 'titik'}
    for i, k in enumerate(('kepala', 'tinggi', 'lebar', 'garis')):
        try:
            v = float(c.get(k, GAYA[g][i]))
        except (TypeError, ValueError):
            v = GAYA[g][i]
        o[k] = min(BATAS[k][1], max(BATAS[k][0], v))
    for k, d in WARNA.items():
        v = str(c.get(k) or d)
        o[k] = v if len(v) == 7 and v[0] == '#' and all(x in '0123456789abcdefABCDEF' for x in v[1:]) else d
    o['kotak'] = min(1, max(0, float(c.get('kotak') or 0))) if str(c.get('kotak') or 0).replace('.', '', 1).isdigit() else 0
    o['motif'] = c.get('motif') if c.get('motif') in MOTIF else 'polos'
    v = str(c.get('warna_motif') or ''); o['warna_motif'] = v if len(v) == 7 and v[0] == '#' and all(x in '0123456789abcdefABCDEF' for x in v[1:]) else '#ffffff'
    o['warna_asli'] = bool(c.get('warna_asli'))  # pemeran tetap berwarna di gaya coret, supaya semut tidak menjadi putih
    o['bagian'] = rapikan_bagian(c.get('bagian'))
    o['gambar'] = boneka.rapikan_gambar(c.get('gambar'))
    if o['gambar']:  # karakter dari gambar unggahan: ukuran mengikuti gambarnya
        o.update(boneka.ukuran(o['gambar']['depan']), baju=o['gambar']['aksen'], bagian=[], tokoh='polos', kotak=0, motif='polos')
    return o


def superbulat(c, h, k, tegak=1.0):
    """Kepala: 0 = bulat, 1 = kotak bersudut tumpul."""
    n = 2 + 6 * k * k + 2 * k
    for i in range(72):
        a = i * math.tau / 72; x, y = math.cos(a), math.sin(a); r = (abs(x) ** n + abs(y) ** n) ** (-1 / n)
        (c.move_to if i == 0 else c.line_to)(x * r * h, y * r * h * tegak)
    c.close_path()


class Lapis:
    """Kumpulan bentuk. Digambar dua kali kalau perlu: tepi (garis atau kertas putih), lalu isi."""

    def __init__(self, ctx, garis, kertas):
        self.c, self.garis, self.kertas, self.p, self.putih = ctx, garis, kertas, [], 5.5

    def isi(self, jalur, warna, tepi=True):
        self.p.append((self.c.get_matrix(), jalur, warna, 0, tepi))

    def tali(self, jalur, warna, tebal, tepi=True):
        self.p.append((self.c.get_matrix(), jalur, warna, tebal, tepi))

    def motif(self, jalur, warna, jenis, kotak):
        """Corak di dalam bentuk yang sama dengan jalur. kotak = (x0, y0, x1, y1, langkah)."""
        self.p.append((self.c.get_matrix(), jalur, warna, (jenis, kotak), False))

    def _corak(self, b):
        m, jalur, w, (jenis, (x0, y0, x1, y1, d)), _ = b; c = self.c
        c.save(); c.set_matrix(m); c.new_path(); jalur(c); c.clip(); c.set_source_rgb(*w); nx, ny = int((x1 - x0) / d) + 2, int((y1 - y0) / d) + 2; xm = (x0 + x1) / 2
        if jenis in ('garis', 'kotak'):
            for i in range(ny):
                if i % 2 == 0:
                    c.rectangle(x0 - 5, y0 + (i + .4) * d, x1 - x0 + 10, d * (1 if jenis == 'garis' else .55)); c.fill()
        if jenis in ('belang', 'kotak'):
            q = int(nx / 2) // 2 * 2 + 2
            for i in range(-q, q + 1):
                if i % 2 == 0:
                    c.rectangle(xm + (i - (.5 if jenis == 'belang' else .27)) * d, y0 - 5, d * (1 if jenis == 'belang' else .55), y1 - y0 + 20); c.fill()
        if jenis == 'bintik':
            for j in range(ny + 1):
                for i in range(-nx, nx + 1):
                    c.new_sub_path(); c.arc(xm + (i + (.5 if j % 2 else 0)) * d * 1.5, y0 + (j + .3) * d * 1.15, d * .36, 0, math.tau); c.fill()
        c.restore()

    def bulat(self, x, y, rx, ry, warna, tepi=True):
        def j(c):
            c.save(); c.translate(x, y); c.scale(max(rx, .01), max(ry, .01)); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi)
            c.close_path(); c.restore()
        self.isi(j, warna, tepi)

    def _satu(self, b, e, w):
        m, jalur, _, tebal, _ = b
        c = self.c
        c.set_matrix(m); c.new_path(); jalur(c); c.set_source_rgb(*w)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if tebal:
            c.set_line_width(tebal + 2 * e); c.stroke()
        elif e:
            c.set_line_width(2 * e); c.fill_preserve(); c.stroke()
        else:
            c.fill()

    def gambar(self):
        awal = self.c.get_matrix()
        if self.kertas:
            for b in self.p:
                if b[4]:
                    self._satu(b, self.garis + self.putih, WHITE)
        for b in self.p:
            if isinstance(b[3], tuple):
                self._corak(b); continue
            if self.garis and b[4]:
                self._satu(b, self.garis, INK)
            self._satu(b, 0, b[2])
        self.c.set_matrix(awal)


def garis(x0, y0, x1, y1, lx=0, ly=0):
    def j(c):
        mx, my = (x0 + x1) / 2 + lx, (y0 + y1) / 2 + ly
        c.move_to(x0, y0); c.curve_to((x0 + 2 * mx) / 3, (y0 + 2 * my) / 3, (x1 + 2 * mx) / 3, (y1 + 2 * my) / 3, x1, y1)
    return j


def poli(*t):
    def j(c):
        c.move_to(*t[0]); [c.line_to(*q) for q in t[1:]]; c.close_path()
    return j


def pose(aksi, t, G):
    """Posisi tangan, kaki, dan badan. Koordinat: x kanan, y ke atas = negatif, 0 = lantai."""
    h, tb, w, leg, sh, hy = G
    s, k = math.sin, math.cos
    diam = tb * 0.72
    p = dict(kiri=(-w - 14, sh + diam), kanan=(w + 14, sh + diam), kaki_ki=(-w * .5, 0), kaki_ka=(w * .5, 0), y=0, miring=0,
             kepala=s(t * 1.6) * .02, geser=0, baring=False, duduk=False, depan=False, napas=1 + .012 * s(t * 2.6))
    atas = hy - h * .75
    if aksi == 'talk':
        p['kanan'] = (w + 22 + 4 * s(t * 7), sh + 4 + 8 * s(t * 5)); p['kepala'] = .05 * s(t * 3)
    elif aksi in ('walk', 'run'):
        f, a = (7, .5) if aksi == 'walk' else (13, 1)
        q = s(t * f)
        p['kaki_ki'] = (-w * .3 + q * w * (.7 + a * .5), -max(0, k(t * f)) * 14 * a)
        p['kaki_ka'] = (w * .3 - q * w * (.7 + a * .5), -max(0, -k(t * f)) * 14 * a)
        p['kiri'] = (-w * .6 - q * 26 * a - 8, sh + diam * (.85 if aksi == 'walk' else .45))
        p['kanan'] = (w * .6 + q * 26 * a + 8, sh + diam * (.85 if aksi == 'walk' else .45))
        p['y'] = -abs(s(t * f)) * 5 * a; p['miring'] = .05 if aksi == 'walk' else .17
    elif aksi in ('jump', 'celebrate'):
        q = abs(s(t * (3.4 if aksi == 'jump' else 5)))
        p['y'] = -q * (46 if aksi == 'jump' else 20)
        p['kiri'] = (-w - 24, atas + 6 * s(t * 11)); p['kanan'] = (w + 24, atas - 6 * s(t * 11))
        p['kaki_ki'] = (-w * .75, -q * 9); p['kaki_ka'] = (w * .75, -q * 9)
    elif aksi == 'fall':
        q = min(1, t * 1.6)
        p['miring'] = 1.25 * q * q; p['kiri'] = (-w - 26, sh - 14); p['kanan'] = (w + 28, sh - 8)
        p['kaki_ki'] = (-w * .9, -8 * q); p['kaki_ka'] = (w * .9, -16 * q); p['y'] = -8 * q; p['geser'] = -34 * q
    elif aksi == 'facepalm':
        p['kanan'] = (h * .2, hy + h * .02); p['depan'] = True; p['kepala'] = .1 + .02 * s(t * 3)
    elif aksi == 'shrug':
        q = .5 + .5 * s(t * 3)
        p['kiri'] = (-w - 30, sh + 2 - 6 * q); p['kanan'] = (w + 30, sh + 2 - 6 * q); p['kepala'] = .12; p['bahu'] = -4 * q
    elif aksi == 'point':
        p['kanan'] = (w + 44 + 3 * s(t * 6), sh + 2)
    elif aksi == 'dance':
        q = s(t * 6)
        p['kiri'] = (-w - 26, sh + (atas - sh) * (.5 + .5 * q)); p['kanan'] = (w + 26, sh + (atas - sh) * (.5 - .5 * q))
        p['miring'] = .1 * q; p['y'] = -abs(k(t * 6)) * 6; p['kepala'] = -.12 * q; p['kaki_ki'] = (-w * .7, -max(0, q) * 10)
    elif aksi == 'sleep':
        p['baring'] = True
    elif aksi == 'shiver':
        p['geser'] = 2.2 * s(t * 46); p['kiri'] = (w * .35, sh + tb * .42); p['kanan'] = (-w * .35, sh + tb * .55); p['depan'] = True
    elif aksi in ('sit', 'type'):
        p['duduk'] = True
        if aksi == 'type':
            p['kiri'] = (w * .2 + 14, sh + tb * .62 + 3 * s(t * 17)); p['kanan'] = (w + 22, sh + tb * .62 + 3 * k(t * 19)); p['depan'] = True
    return p


def mata_tertutup(C):
    """Kacamata hitam di posisi normal menutup mata, jadi matanya tidak digambar supaya tidak mencuat dari bingkainya."""
    return any(q.get('paket') == 'kacamata_hitam' and abs(q['geser'][0]) < .12 and abs(q['geser'][1]) < .12 and q['skala'] >= .75 for q in C.get('bagian') or [])


def wajah(L, C, h, tk, expr, buka, t, coret, hewan, mulut=None, sisi=False):
    es = max(2.2, h * .09)
    ex, ey = h * .36, h * .08
    mata, tutup = C['mata'], mata_tertutup(C)
    kedip = (t % 3.4) > 3.28 and expr not in ('shock', 'panic')
    besar = {'shock': 1.5, 'panic': 1.35, 'love': 1.1}.get(expr, 1)
    tali = lambda j, w=.7, c=INK: L.tali(j, c, es * w, False)
    for s in ((1,) if sisi else (-1, 1)):
        x = h * .5 if sisi else s * ex
        if tutup:
            pass
        elif expr == 'love':
            def hati(c, x=x, z=es * 2.6 * (1 + .12 * math.sin(t * 7))):
                c.move_to(x, ey + z * .8); c.curve_to(x - z * 1.5, ey - z * .3, x - z * .6, ey - z * 1.2, x, ey - z * .35)
                c.curve_to(x + z * .6, ey - z * 1.2, x + z * 1.5, ey - z * .3, x, ey + z * .8)
            L.isi(hati, (.86, .22, .33), False)
        elif expr == 'sleepy' or kedip:
            tali(garis(x - es * 1.6, ey, x + es * 1.6, ey, 0, es * 1.2))
        elif expr == 'cry' or (mata == 'senyum' and expr in ('happy', 'smug')):
            tali(garis(x - es * 1.6, ey, x + es * 1.6, ey, 0, -es * 2.2))
        else:
            if mata == 'bulat' or expr in ('shock', 'panic'):
                r = es * 2.4 * besar * (.85 if mata != 'bulat' else 1)
                L.bulat(x, ey, r + es * .28, r + es * .28, INK, False)
                L.bulat(x, ey, r, r, WHITE, False)
                L.bulat(x + (es * .5 if expr == 'smug' else 0), ey, es * (.7 if expr in ('shock', 'panic') else 1.1), es * (.7 if expr in ('shock', 'panic') else 1.1), INK, False)
            else:
                L.bulat(x + (es * .5 if expr == 'smug' else 0), ey, es * besar, es * besar * 1.15, INK, False)
            if expr == 'smug':
                tali(garis(x - es * 1.9, ey - es * 1.5, x + es * 1.9, ey - es * 1.5), .6)
        by = ey - es * 3.6
        if expr == 'angry':
            tali(garis(x - s * es * 1.9, by + es * 1.7, x + s * es * 1.7, by - es * .2), .8)
        elif expr in ('sad', 'cry', 'panic'):
            tali(garis(x - s * es * 1.7, by - es * .3, x + s * es * 1.8, by + es * 1.2), .65)
        elif expr == 'confused':
            tali(garis(x - es * 1.6, by - (es * 1.3 if s > 0 else -es * .5), x + es * 1.6, by - (es * 1.3 if s > 0 else -es * .5), 0, -es * .7), .65)
        elif expr == 'shock':
            tali(garis(x - es * 1.6, by - es * 1.4, x + es * 1.6, by - es * 1.4, 0, -es * 1.1), .65)
        if not coret and expr not in ('shock', 'angry'):
            pipi = tuple(a * .62 + b * .38 for a, b in zip(rgb(C['kulit']), PINK))
            L.bulat(h * .3 if sisi else s * h * .62, h * .36, h * .13, h * .08, pipi, False)
        if expr == 'cry':
            q = (t * 1.4 + (.5 if s > 0 else 0)) % 1
            L.bulat(x + s * es * .6, ey + h * (.2 + .6 * q), es * .8, es * 1.25, (.33, .66, .93), False)
    if hewan:
        L.bulat(h * 1.04 if sisi else 0, h * (.2 if sisi else .29), h * .1, h * .07, INK, False)
    my, m = h * (.5 if not hewan else .52), h * .2
    geser = L.c.get_matrix()
    if sisi:
        m *= .72; L.c.translate(h * (.78 if hewan else .62), 0)
    if expr == 'panic':
        L.bulat(h * (-1.25 if sisi else .78), -h * .42, es * .9, es * 1.4, (.33, .66, .93), False)
    if mulut and mulut[1] > .1:
        rx, ry, gigi = m * mulut[0], h * .23 * mulut[1], mulut[2] and mulut[1] > .3
        L.bulat(0, my + ry * .3, rx, ry, (.36, .11, .10), False)
        if gigi:
            L.isi(lambda c: (c.save(), c.translate(0, my + ry * .3), c.scale(rx * .92, ry * .92), c.arc(0, 0, 1, math.pi + .5, -.5), c.close_path(), c.restore()), WHITE, False)
        if mulut[1] > .55:
            L.bulat(0, my + ry * .9, rx * .6, ry * .34, (.88, .40, .38), False)
    elif buka > .08 or (expr in ('shock', 'panic') and not mulut):
        b = max(buka, .75 if expr == 'shock' else .45 if expr == 'panic' else 0)
        rx = m * (.55 if expr == 'shock' else .8 + .15 * b)
        ry = h * .05 + h * .17 * b
        L.bulat(0, my + ry * .3, rx, ry, (.36, .11, .10), False)
        if b > .35:
            L.bulat(0, my + ry * .85, rx * .6, ry * .36, (.88, .40, .38), False)
    elif expr in ('sad', 'cry', 'angry'):
        tali(garis(-m * .9, my + h * .08, m * .9, my + h * .08, 0, -h * .2))
    elif expr == 'smug':
        tali(garis(-m * .4, my + h * .05, m * 1.2, my - h * .04, 0, h * .1))
    elif expr == 'confused':
        tali(lambda c: (c.move_to(-m, my), c.curve_to(-m * .5, my - h * .1, 0, my + h * .1, m, my - h * .02)))
    elif expr == 'sleepy':
        L.bulat(0, my, m * .32, h * .045 * (1.3 + .4 * math.sin(t * 2)), (.36, .11, .10), False)
    else:
        tali(garis(-m, my - h * .04, m, my - h * .04, 0, h * .26))
    L.c.set_matrix(geser)


def badan_samping(L, C, G, aksi, t, expr, mulut, bawa, kulit, celana, baju, helai, pasang, U):
    """Tokoh dilihat dari samping, menghadap kanan. Dipakai saat berjalan dan berlari."""
    c, (h, tb, w, leg, sh, hy) = L.c, G
    lari, hip, coret, hewan = aksi == 'run', -leg, C['gaya'] == 'coret', C['tokoh'] != 'orang'
    f, a = (13, 1.0) if lari else (7, .72)
    q, k = math.sin(t * f), math.cos(t * f)
    gelap = lambda v, n=.8: v if coret else tuple(x * n for x in v)
    b, ay = w * .74, leg * a  # setengah tebal badan, panjang langkah
    c.translate(0, -abs(k) * (6 if lari else 2.5)); c.rotate(.15 if lari else .035)

    def kaki(s, warna):
        fx, fy = s * q * ay, -max(0, s * k) * leg * (.55 if lari else .3)
        L.tali(garis(0, hip, fx, fy - 6, leg * .16 * max(0, s * k), 0), warna, w * .62)
        L.bulat(fx + w * .3, fy - 3, w * .56, 6.5, INK)

    def lengan(s, warna, tangan, pegang=False):
        bahu = sh + 13
        if pegang:
            tx, ty = b + 24, sh + tb * .42 + 2 * math.sin(t * 6)
        elif lari:
            tx, ty = -s * q * tb * .5 + 7, sh + tb * .52 - max(0, -s * q) * tb * .16
        else:
            tx, ty = -s * q * tb * .42 + 2, sh + tb * .74 - abs(q) * tb * .06
        L.tali(garis(0, bahu, tx, ty, -5 if not pegang else 0, 6 if lari or pegang else 0), warna, w * .46)
        if pegang:
            from latar import barang
            barang(L, bawa, tx + 3, ty, 1.0, t, coret)
        n = 'tangan_ki' if s == 1 else 'tangan_ka'
        pasang(n, 0, tx, ty, ut, True); pasang(n, 1, tx, ty, ut, True); L.bulat(tx, ty, w * .27, w * .27, tangan); pasang(n, 2, tx, ty, ut, True)
    ub, uk, ut, tengah = U; b0 = (w, tb, w * .74, w)
    pasang('badan', 0, 0, tengah, b0, True); pasang('kepala', 0, h * .06, hy, uk, True)
    if C['tokoh'] == 'orang' and C['rambut'] == 'panjang' and C['kotak'] <= .12:
        L.isi(lambda c: (c.move_to(-h * .1, hy - h * .95), c.curve_to(-h * 1.25, hy - h * .9, -h * 1.2, sh, -h * (1.05 + .08 * q), sh + tb * .42),
                         c.line_to(-h * .3, sh + tb * .42), c.curve_to(-h * .2, sh, 0, hy, h * .2, hy), c.close_path()), helai)
    if C['tokoh'] == 'kucing':
        L.tali(garis(-b * .8, hip - 4, -b - 30, hip - 28 + 5 * math.sin(t * 4), -10, 14), kulit, 9)
    if C['tokoh'] == 'beruang':
        L.bulat(-b - 1, hip - 13, 6, 6, kulit)
    if C['tokoh'] == 'kelinci':
        L.bulat(-b - 2, hip - 12, 8, 8, WHITE)
    lengan(-1, gelap(baju), gelap(kulit)); kaki(-1, gelap(celana)); kaki(1, celana)
    torso = lambda c: (c.move_to(-b, sh + 13), c.curve_to(-b, sh + 2, -b + 5, sh, -b + 11, sh), c.line_to(b - 11, sh), c.curve_to(b - 4, sh, b, sh + 3, b, sh + 13),
                     c.line_to(b * 1.06, hip + 4), c.curve_to(b * .6, hip + 9, -b * .6, hip + 9, -b * 1.06, hip + 4), c.close_path())
    L.isi(torso, baju)
    if C['motif'] != 'polos':
        L.motif(torso, rgb(C['warna_motif']), C['motif'], (-b * 1.06, sh, b * 1.06, hip + 9, max(5, tb / 7)))
    pasang('badan', 1, 0, tengah, b0, True); pasang('badan', 2, 0, tengah, b0, True)
    c.save(); c.translate(0, sh); c.rotate(.03 * math.sin(t * f * 2)); c.translate(h * .06, hy - sh)
    kepala_samping(L, C, h, sh - hy, tb, b, kulit, helai, gelap(kulit), hewan)
    pasang('kepala', 1, 0, 0, uk, True)
    wajah(L, C, h, None, expr, 0, t, coret, hewan, mulut, True)
    pasang('kepala', 2, 0, 0, uk, True)
    c.restore()
    lengan(1, gelap(baju, .9), kulit, bawa in ('phone', 'coffee', 'wallet', 'money'))


def kepala_samping(L, C, h, leher, tb, b, kulit, helai, kulit2, hewan):
    tk, r = C['tokoh'], C['rambut']
    if hewan:
        if tk == 'kucing':
            for d, w in ((.42, kulit2), (0, kulit)):
                L.isi(poli((h * (d - .52), -h * .62), (h * (d - .3), -h * 1.32), (h * (d + .22), -h * .78)), w)
        elif tk == 'beruang':
            for d, w in ((.45, kulit2), (0, kulit)):
                L.bulat(h * (d - .3), -h * .8, h * .3, h * .3, w)
        elif tk == 'kelinci':
            for d, w in ((.3, kulit2), (0, kulit)):
                L.bulat(h * (d - .32), -h * 1.32, h * .2, h * .62, w)
        L.bulat(h * .74, h * .34, h * .36, h * .3, kulit); (L.isi(lambda c: superbulat(c, h, C['kotak'], .9), kulit) if C['kotak'] > .12 else L.bulat(0, 0, h, h * .9, kulit))
        return L.bulat(h * .72, h * .34, h * .32, h * .26, kulit, False)
    if C['kotak'] > .12:
        return L.isi(lambda c: superbulat(c, h, C['kotak']), kulit)
    L.bulat(h * .98, h * .22, h * .14, h * .12, kulit)
    if r == 'hijab':
        L.isi(lambda c: (c.move_to(-h * .95, h * .3), c.line_to(-b * 1.15, leher + tb * .32), c.curve_to(-b * .4, leher + tb * .56, b * .6, leher + tb * .54, b * 1.12, leher + tb * .26),
                         c.line_to(h * .62, h * .6), c.close_path()), helai)
        L.bulat(h * .1, h * .06, h * .9, h * .92, kulit)
        return L.isi(lambda c: (c.arc(0, h * .02, h * 1.12, .95, 2 * math.pi - .95), c.curve_to(h * .1, -h * .62, h * .02, h * .5, h * .652, h * .931), c.close_path()), helai)
    L.bulat(0, 0, h, h, kulit)
    if r in ('pendek', 'panjang'):
        L.isi(lambda c: (c.arc(0, 0, h * 1.03, 2.62, 2 * math.pi - .5), c.curve_to(h * .62, -h * .5, h * .2, -h * .52, h * .02, -h * .3),
                         c.curve_to(-h * .06, -h * .05, -h * .3, 0, -h * .4, h * .2), c.curve_to(-h * .5, h * .42, -h * .7, h * .5, -h * .894, h * .512), c.close_path()), helai)
    elif r == 'topi':
        L.isi(lambda c: (c.arc(0, -h * .22, h * .99, math.pi, 0), c.close_path()), helai)
        L.tali(garis(h * .1, -h * .24, h * 1.5, -h * .2), helai, h * .15)
    L.bulat(-h * .16, h * .14, h * .17, h * .21, kulit); L.bulat(-h * .14, h * .15, h * .08, h * .11, kulit2, False)


def karakter(ctx, x, lantai, skala, C, expr='happy', buka=0.0, t=0.0, aksi='idle', balik=False, bawa=None, mulut=None, papan='', kasur=True):
    if C.get('gambar'):
        return boneka.gambar(ctx, x, lantai, skala, C, expr, t, aksi, balik, bawa, mulut, papan, kasur, C['gaya'] == 'coret')
    h, tb, w = C['kepala'], C['tinggi'], C['lebar']
    leg = tb * .75
    sh, hy = -leg - tb, -leg - tb - h * .82
    coret, hewan = C['gaya'] == 'coret', C['tokoh'] != 'orang'
    kulit, celana = (WHITE, WHITE) if coret and not C.get('warna_asli') else (rgb(C['kulit']), rgb(C['celana']))
    baju, helai = rgb(C['baju']), rgb(C['helai'])
    p = pose(aksi, t, (h, tb, w, leg, sh, hy))
    pegang = bawa in ('phone', 'coffee', 'wallet', 'money') and aksi in ('idle', 'talk', 'sit', 'walk', 'shrug', 'point')
    if pegang:
        p['kanan'] = (w + 20, sh + 6 + 2 * math.sin(t * 3))
    if papan:  # memegang kertas di depan dada
        p['kiri'], p['kanan'], p['depan'] = (-max(w, 27) - 21, sh + tb * .66), (max(w, 27) + 21, sh + tb * .66), True
    ctx.save(); ctx.translate(x, lantai); ctx.scale(-skala if balik else skala, skala); ctx.translate(p['geser'], p['y'])
    L = Lapis(ctx, C['garis'], C['gaya'] == 'kertas')
    BG = uraikan(C.get('bagian') or [], C['kulit'] if not coret or C.get('warna_asli') else '#ffffff')
    ub, uk, ut = (w, tb, w * .74, w), (h, h, h, h), (w, w, w, w)
    tengah = -(leg + tb / 2)
    def pasang(di, lapis, x, y, u, sisi=False):
        if BG:
            ctx.save(); ctx.translate(x, y); gambar_bagian(L, BG, di, lapis, u, sisi, t, rgb); ctx.restore()
    if aksi in ('walk', 'run') and not papan:
        ctx.translate(-p['geser'], -p['y'])
        badan_samping(L, C, (h, tb, w, leg, sh, hy), aksi, t, expr, mulut if mulut or not buka else (.9, buka, True), bawa, kulit, celana, baju, helai, pasang, (ub, uk, ut, tengah))
        L.gambar(); ctx.restore()
        return
    if p['duduk']:
        d = leg * .3
        L.bulat(0, -leg + d + 5, w * 1.25, 6, (.55, .38, .26)); L.tali(garis(-w * .8, -leg + d + 8, -w * .95, 0), (.45, .30, .20), 5)
        L.tali(garis(w * .8, -leg + d + 8, w * .95, 0), (.45, .30, .20), 5)
        ctx.translate(0, d)
        p['kaki_ki'], p['kaki_ka'] = (w * .15 + 6, -d), (w * .95 + 14, -d)
    if p['baring']:
        if kasur:
            L.isi(lambda c: rrect(c, -tb - leg - h * 1.9, -9, tb + leg + h * 2.6, 9, 4), (.62, .74, .86))
            L.bulat(-tb - leg - h * .75, -h * .42, h * .95, h * .36, WHITE if not coret else (.93, .93, .9))
        ctx.translate(h * .5, -h * .62); ctx.rotate(-math.pi / 2); ctx.translate(0, 0)
    ctx.rotate(p['miring'])
    hip = -leg
    pasang('badan', 0, 0, tengah, ub)
    ctx.save(); ctx.translate(0, sh); ctx.rotate(p['kepala']); ctx.translate(0, hy - sh); pasang('kepala', 0, 0, 0, uk); ctx.restore()
    if C['tokoh'] == 'orang' and C['rambut'] == 'panjang' and C['kotak'] <= .12:
        ctx.save(); ctx.translate(0, sh); ctx.rotate(p['kepala']); ctx.translate(0, -sh)
        L.isi(lambda c: (c.move_to(-h * 1.02, hy), c.curve_to(-h * 1.15, sh, -h * 1.0, sh + tb * .45, -h * .5, sh + tb * .45), c.line_to(h * .5, sh + tb * .45),
                         c.curve_to(h * 1.0, sh + tb * .45, h * 1.15, sh, h * 1.02, hy), c.close_path()), helai)
        ctx.restore()
    if C['tokoh'] == 'kucing':
        L.tali(garis(w * .7, hip - 4, w + 28, hip - 30 + 5 * math.sin(t * 4), 10, 14), kulit, 9)
    for (fx, fy), s in ((p['kaki_ki'], -1), (p['kaki_ka'], 1)):
        L.tali(garis(s * w * .5, hip, fx, fy - 6, (w * .55 if p['duduk'] else 0), (-6 if p['duduk'] else 0)), celana, w * .62)
        L.bulat(fx + w * .16, fy - 3, w * .52, 6.5, INK)
    bahu = sh + 12 + p.get('bahu', 0)
    def lengan(s, tangan):
        tx, ty = tangan
        L.tali(garis(s * (w - 2), bahu, tx, ty, s * 5, 5), baju, w * .46)
        if pegang and s == 1:
            from latar import barang
            barang(L, bawa, tx + 3, ty, 1.0, t, coret)
        if p['depan']:  # tangan di depan muka atau baju: tepi sedikit gelap supaya tidak menyatu
            L.bulat(tx, ty, w * .27 + 1.6, w * .27 + 1.6, tuple(v * .74 for v in kulit))
        pasang('tangan_ka' if s == 1 else 'tangan_ki', 0, tx, ty, ut); pasang('tangan_ka' if s == 1 else 'tangan_ki', 1, tx, ty, ut)
        L.bulat(tx, ty, w * .27, w * .27, kulit); pasang('tangan_ka' if s == 1 else 'tangan_ki', 2, tx, ty, ut)
    if not p['depan']:
        lengan(-1, p['kiri']); lengan(1, p['kanan'])
    elif aksi == 'facepalm' and not papan:
        lengan(-1, p['kiri'])
    ctx.save(); ctx.translate(0, hip); ctx.scale(1, p['napas']); ctx.translate(0, -hip)
    torso = lambda c: (c.move_to(-w, sh + 12), c.curve_to(-w, sh + 2, -w + 4, sh, -w + 12, sh), c.line_to(w - 12, sh), c.curve_to(w - 4, sh, w, sh + 2, w, sh + 12),
                     c.line_to(w * 1.05, hip + 4), c.curve_to(w * .6, hip + 9, -w * .6, hip + 9, -w * 1.05, hip + 4), c.close_path())
    L.isi(torso, baju)
    if C['motif'] != 'polos':
        L.motif(torso, rgb(C['warna_motif']), C['motif'], (-w * 1.06, sh, w * 1.06, hip + 9, max(5, tb / 7)))
    ctx.restore()
    pasang('badan', 1, 0, tengah, ub); pasang('badan', 2, 0, tengah, ub)
    ctx.save(); ctx.translate(0, sh); ctx.rotate(p['kepala']); ctx.translate(0, hy - sh)
    kepala(L, C, h, sh - hy, tb, w, kulit, helai, hewan)
    pasang('kepala', 1, 0, 0, uk)
    wajah(L, C, h, None, expr, buka, t, coret, hewan, mulut)
    pasang('kepala', 2, 0, 0, uk)
    ctx.restore()
    if p['depan']:
        if papan:  # lengan di belakang kertas, tangan di depannya
            lengan(-1, p['kiri']); lengan(1, p['kanan'])
            q = max(w, 27) + 22; kertas_teks(L, C, papan, -q, sh + min(tb * .16, 9), 2 * q, max(34, min(tb, 44)), w * .27 + 4)
            for s in (-1, 1):
                L.bulat(s * (max(w, 27) + 21), sh + tb * .66, w * .27 + 1.6, w * .27 + 1.6, tuple(v * .74 for v in kulit)); L.bulat(s * (max(w, 27) + 21), sh + tb * .66, w * .27, w * .27, kulit)
        elif aksi != 'facepalm':
            lengan(-1, p['kiri'])
        if aksi == 'type' and not papan:
            y = sh + tb * .74
            L.isi(poli((4, y), (w + 34, y), (w + 34, y + 5), (4, y + 5)), (.45, .47, .50))
            L.isi(poli((w + 30, y), (w + 44, y - 32), (w + 49, y - 32), (w + 36, y)), (.62, .64, .67))
        if not papan:
            lengan(1, p['kanan'])
    L.gambar()
    ctx.restore()
    if aksi == 'sleep':
        ctx.save(); ctx.translate(x, lantai); ctx.scale(skala, skala); ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for i in range(3):
            q = (t * .5 + i / 3) % 1
            ctx.set_source_rgba(*INK, 1 - q); ctx.set_font_size(10 + 12 * q)
            ctx.move_to((-1 if not balik else 1) * (tb + leg) * .75 + 20 * q, -h * 1.75 - 34 * q); ctx.show_text('z')
        ctx.restore()


def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def kepala(L, C, h, leher, tb, w, kulit, helai, hewan):
    tk, r = C['tokoh'], C['rambut']
    if tk == 'kucing':
        for s in (-1, 1):
            L.isi(poli((s * h * .92, -h * .25), (s * h * .82, -h * 1.3), (s * h * .18, -h * .82)), kulit)
    elif tk == 'beruang':
        for s in (-1, 1):
            L.bulat(s * h * .74, -h * .72, h * .32, h * .32, kulit)
    elif tk == 'kelinci':
        for s in (-1, 1):
            L.bulat(s * h * .4, -h * 1.35, h * .2, h * .62, kulit)
    if hewan and C['kotak'] <= .12:
        return L.bulat(0, 0, h, h * .9, kulit)
    if C['kotak'] > .12:
        return L.isi(lambda c: superbulat(c, h, C['kotak'], .9 if hewan else 1), kulit)
    if r == 'hijab':
        L.isi(lambda c: (c.move_to(-h * .95, h * .45), c.line_to(-w * 1.1, leher + tb * .3), c.curve_to(-w * .5, leher + tb * .55, w * .5, leher + tb * .55, w * 1.1, leher + tb * .3),
                         c.line_to(h * .95, h * .45), c.close_path()), helai)
        L.bulat(0, h * .02, h * 1.1, h * 1.14, helai)
        return L.bulat(0, h * .1, h * .82, h * .84, kulit, False)
    for s in (-1, 1):
        L.bulat(s * h, h * .1, h * .16, h * .2, kulit)
    L.bulat(0, 0, h, h, kulit)
    if r in ('pendek', 'panjang'):
        L.isi(lambda c: (c.arc(0, 0, h * 1.03, math.pi + .02, -.02), c.curve_to(h * .75, -h * .5, h * .5, -h * .55, h * .1, -h * .48),
                         c.curve_to(-h * .4, -h * .42, -h * .8, -h * .35, -h * 1.03, 0), c.close_path()), helai)
    elif r == 'topi':
        L.isi(lambda c: (c.arc(0, -h * .22, h * .99, math.pi, 0), c.close_path()), helai)
        L.tali(garis(0, -h * .24, h * 1.3, -h * .2), helai, h * .15)



def kertas_teks(L, C, teks, x, y, w, h, tepi):
    """Kertas berisi teks 1-4 kata, dipegang tokoh."""
    from latar import baris, huruf
    c = L.c
    L.isi(lambda k: rrect(k, x, y, w, h, 2.5), (1, .99, .94))
    uk = h * .46
    while True:
        huruf(c, C['gaya'], uk); b = baris(c, str(teks), w - 2 * tepi)
        if (len(b) * uk * 1.12 < h - 4 and max(c.text_extents(q)[2] for q in b) <= w - 2 * tepi) or uk < 4:
            break
        uk *= .92
    for i, q in enumerate(b):
        def j(k, q=q, i=i):
            huruf(k, C['gaya'], uk); e = k.text_extents(q)
            k.move_to(x + w / 2 - e[2] / 2 - e[0], y + h / 2 + (i - (len(b) - 1) / 2) * uk * 1.1 + uk * .36); k.text_path(q)
        L.isi(j, INK, False)
