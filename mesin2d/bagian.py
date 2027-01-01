"""Bentuk dasar 3D yang diproyeksikan ke gambar 2D: tampak depan (x,y) atau samping (z,y). Rumus sama dengan bagian.js."""
import json
import math
import os

PAKET = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bagian.json'), encoding='utf-8'))
BENTUK = ('bola', 'kotak', 'kerucut', 'silinder', 'pil', 'daun', 'cincin', 'bintang', 'hati', 'lengkung')
TEMPAT = ('kepala', 'badan', 'tangan_ki', 'tangan_ka')
BATAS_BENTUK = 60


def _angka(v, a, b, d):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    return min(b, max(a, v)) if v == v else d


def _tiga(v, a, b, d):
    v = v if isinstance(v, (list, tuple)) else ()
    return [_angka(v[i] if i < len(v) else None, a, b, d[i]) for i in range(3)]


def _warna(v, d):
    v = str(v or '')
    return v if v == 'kulit' or (len(v) == 7 and v[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in v[1:])) else d


def rapikan_bagian(daftar):
    """Isian pembeli atau AI -> daftar yang aman. Bagian: {paket, warna, warna2, skala, geser} atau {bentuk:[...]} buatan sendiri."""
    out, n = [], 0
    for q in daftar if isinstance(daftar, list) else []:
        if not isinstance(q, dict):
            continue
        o = dict(skala=_angka(q.get('skala'), .4, 2.2, 1), geser=_tiga(q.get('geser'), -2, 2, (0, 0, 0)), putar=_angka(q.get('putar'), -180, 180, 0))
        if q.get('paket') in PAKET:
            k = PAKET[q['paket']]
            o.update(paket=q['paket'], warna=_warna(q.get('warna'), k['A']), warna2=_warna(q.get('warna2'), k['B'])); n += len(k['isi'])
        else:
            isi = []
            for b in (q.get('bentuk') if isinstance(q.get('bentuk'), list) else [])[:20]:
                if isinstance(b, dict) and b.get('b') in BENTUK:
                    z = dict(b=b['b'], di=b.get('di') if b.get('di') in TEMPAT else 'kepala', p=_tiga(b.get('p'), -4, 4, (0, 0, 0)), u=_tiga(b.get('u'), .015, 3.5, (.2, .2, .2)),
                             r=_tiga(b.get('r'), -360, 360, (0, 0, 0)), w=_warna(b.get('w'), '#ef9f27'), k=1 if b.get('k') else 0, g=_angka(b.get('g'), 0, 30, 0),
                             d=_angka(b.get('d'), -1.5, 1.5, 0), dz=_angka(b.get('dz'), -1.5, 1.5, 0), t=_angka(b.get('t'), .05, 1, .3), bulat=_angka(b.get('bulat'), 0, 1, .2))
                    z['l'] = b['l'] if b.get('l') in (0, 1, 2) else 0 if z['p'][2] < -.05 else 1
                    isi.append(z)
            if not isi:
                continue
            o.update(bentuk=isi); n += len(isi)
        if n > BATAS_BENTUK:
            break
        out.append(o)
    return out


def uraikan(daftar, kulit):
    """Semua bagian -> daftar bentuk tunggal: ukuran, geseran, cermin, dan putaran paket sudah diterapkan."""
    out = []
    for q in daftar:
        isi = PAKET[q['paket']]['isi'] if 'paket' in q else q['bentuk']
        s, g, a = q['skala'], q['geser'], math.radians(q['putar']); n = len(isi)
        pusat = [0 if any(z.get('k') for z in isi) else sum(z['p'][0] for z in isi) / n, sum(z['p'][1] for z in isi) / n, sum(z['p'][2] for z in isi) / n]
        ca, sa = math.cos(a), math.sin(a)
        for z in isi:
            w = {'A': q.get('warna'), 'B': q.get('warna2')}.get(z['w'], z['w'])
            e = dict(z, w=redup(kulit, .93 if z.get('l') else 1) if w == 'kulit' else w, u=[v * s for v in z['u']], p=[pusat[i] + (z['p'][i] - pusat[i]) * s + g[i] for i in range(3)], kl=w == 'kulit' and not z.get('l'), q=a)
            for m in (0, 1) if z.get('k') else (0,):
                f = dict(e, p=[-e['p'][0], e['p'][1], e['p'][2]], r=[z['r'][0], -z['r'][1], -z['r'][2]], d=-z.get('d', 0), m=1) if m else e
                if a:
                    x, y = f['p'][0] - pusat[0] - (0 if pusat[0] == 0 else g[0]), f['p'][1] - pusat[1] - g[1]
                    f = dict(f, p=[f['p'][0] - x + x * ca - y * sa, f['p'][1] - y + x * sa + y * ca, f['p'][2]])
                out.append(f)
    return out


def putar(v, r):
    x, y, z = v
    c, s = math.cos(r[2]), math.sin(r[2]); x, y = x * c - y * s, x * s + y * c
    c, s = math.cos(r[1]), math.sin(r[1]); x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(r[0]), math.sin(r[0]); y, z = y * c - z * s, y * s + z * c
    return x, y, z


def _cakram(a, c, y, n=20):
    return [(a * math.cos(i * math.tau / n), y, c * math.sin(i * math.tau / n)) for i in range(n)]


def _elips(a, b, c, y=0):
    return [(a * math.cos(q) * math.cos(f), y + b * math.sin(f), c * math.sin(q) * math.cos(f)) for f in [(-.5 + j / 8) * math.pi for j in range(9)] for q in [i * math.tau / 18 for i in range(18)]]


def lingkar_daun(a, b, n=12):
    """Setengah lebar daun di tiap ketinggian: pangkal agak runcing, ujung lancip."""
    return [(a * (math.sin(math.pi * (i / n) ** .8) ** .8 if 0 < i < n else 0), b * i / n) for i in range(n + 1)]


def garis_bintang(a, b):
    return [((a if i % 2 == 0 else a * .46) * math.sin(i * math.pi / 5), (b if i % 2 == 0 else b * .46) * math.cos(i * math.pi / 5)) for i in range(10)]


def garis_hati(a, b, n=28):
    return [(a * .0625 * 16 * math.sin(t) ** 3, b * .0625 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + b * .1) for t in [i * math.tau / n for i in range(n)]]


def jalur_lengkung(b, d, dz, n=14):
    """Garis tengah tanduk atau ekor: naik setinggi b sambil membelok."""
    return [(d * b * (i / n) ** 2, b * (i / n) * (1 - .18 * (abs(d) + abs(dz)) * i / n), dz * b * (i / n) ** 2) for i in range(n + 1)]


def titik(z):
    a, b, c = z['u']; k = z['b']
    if k == 'bola':
        return _elips(a, b, c)
    if k == 'kotak':
        q = min(a, b, c) * z.get('bulat', .2) if min(a, b, c) > .12 * max(a, b) else min(a, b) * z.get('bulat', .2)
        return [(sx * (a - q) + q * math.cos(i * math.tau / 12), sy * (b - q) + q * math.sin(i * math.tau / 12), sz * c) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for i in range(12)]
    if k == 'kerucut':
        return _cakram(a, c, 0) + _cakram(a * .08, c * .08, b, 8)
    if k == 'silinder':
        return _cakram(a, c, 0) + _cakram(a, c, b)
    if k == 'pil':
        return _elips(a, a, c) + _elips(a, a, c, b)
    if k == 'daun':
        return [(s * x, y, e * c * x / a) for x, y in lingkar_daun(a, b) for s in (-1, 1) for e in (-.6, .6)]
    return []


def sampul(P):
    """Garis luar terkecil yang memuat semua titik."""
    P = sorted(set((round(x, 5), round(y, 5)) for x, y in P))
    if len(P) < 3:
        return P
    def sisi(Q):
        o = []
        for p in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 0:
                o.pop()
            o.append(p)
        return o
    a, b = sisi(P), sisi(P[::-1])
    return a[:-1] + b[:-1]


def redup(h, k=.93):
    return '#%02x%02x%02x' % tuple(int(int(h[i:i + 2], 16) * k) for i in (1, 3, 5))


def gambar_bagian(L, bentuk, di, lapis, ukur, sisi, t, rgb):
    """ukur=(px,py,pz,u): satuan posisi dan ukuran. sisi=True: tampak samping menghadap kanan, yang dekat kamera = x negatif."""
    from figur import poli
    px, py, pz, us = ukur
    def dalam(z):
        l = z.get('l', 1)
        if sisi and abs(z['p'][0]) > .12:
            return 0 if z['p'][0] > 0 else max(1, l if l == 2 else 1)
        return l
    pilih = [z for z in bentuk if z['di'] == di and dalam(z) == lapis]
    pilih.sort(key=lambda z: -z['p'][0] if sisi else z['p'][2])
    for z in pilih:
        g = math.radians(z.get('g', 0)) * math.sin(t * 4)
        r = [math.radians(v) for v in z['r']]; r[2] += -g if z.get('m') else g
        ty = py / us if z.get('ht') else 1  # ht: tinggi mengikuti tinggi badan
        cq, sq = math.cos(z.get('q', 0)), math.sin(z.get('q', 0))
        def pro(v):
            x, y, q = putar((v[0], v[1] * ty, v[2]), r)
            x, y = x * cq - y * sq, x * sq + y * cq
            x, y, q = z['p'][0] * px + x * us, z['p'][1] * py + y * us, z['p'][2] * pz + q * us
            return (q if sisi else x), -y
        a, b, c = z['u']; w = rgb(redup(z['w'], .9) if z.get('kl') and lapis else z['w']); k = z['b']
        if k == 'cincin':
            T = [pro((a * math.cos(i * math.tau / 32), b * math.sin(i * math.tau / 32), 0)) for i in range(32)]
            L.tali(poli(*T), w, max(1.2, 2 * c * us))
        elif k in ('bintang', 'hati'):
            G = garis_bintang(a, b) if k == 'bintang' else garis_hati(a, b)
            T = [pro((x, y, c)) for x, y in G]
            luas = abs(sum(T[i][0] * T[i - 1][1] - T[i - 1][0] * T[i][1] for i in range(len(T)))) / 2
            L.isi(poli(*(T if luas > a * b * us * us * .5 else sampul([pro((x, y, e)) for x, y in G for e in (-c, c)]))), w)
        elif k == 'lengkung':
            J = [pro(v) for v in jalur_lengkung(b, z.get('d', 0), z.get('dz', 0))]; n = len(J) - 1; ki, ka = [], []
            for i, (x, y) in enumerate(J):
                x0, y0 = J[max(0, i - 1)]; x1, y1 = J[min(n, i + 1)]; dx, dy = x1 - x0, y1 - y0; h = math.hypot(dx, dy) or 1
                q = a * us * (1 - (1 - z.get('t', .3)) * i / n); ki.append((x - dy / h * q, y + dx / h * q)); ka.append((x + dy / h * q, y - dx / h * q))
            L.isi(poli(*(ki + ka[::-1])), w)
            L.bulat(J[0][0], J[0][1], a * us, a * us, w); q = a * us * z.get('t', .3); L.bulat(J[n][0], J[n][1], q, q, w)
        else:
            T = sampul([pro(v) for v in titik(z)])
            if len(T) > 2:
                L.isi(poli(*T), w)
