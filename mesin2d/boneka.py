"""Karakter dari gambar unggahan pembeli (karakter/depan.png, karakter/samping.png).
Gambarnya dilenturkan dan digerakkan utuh seperti boneka kertas, ditambah mulut, mata, alis, dan tanda perasaan.
Rumusnya sama dengan public/boneka.js di situs: ubah keduanya bersamaan."""
import math
import os

import cairocffi as cairo

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'karakter')
T = 144.0  # tinggi tokoh dalam satuan figur
INK, WHITE, MERAH, BIRU = (0.17, 0.17, 0.16), (1, 1, 1), (.86, .22, .33), (.33, .66, .93)
GELAP, LIDAH = (.36, .11, .10), (.88, .40, .38)
_simpan = {}


def _angka(v, a, b, d):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    return min(b, max(a, v)) if v == v else d


def _hex(v, d):
    v = str(v or ''); return v if len(v) == 7 and v[0] == '#' and all(x in '0123456789abcdefABCDEF' for x in v[1:]) else d


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def muat(nama):
    p = os.path.join(FOLDER, nama + '.png')
    if p not in _simpan:
        try:
            _simpan[p] = cairo.ImageSurface.create_from_png(p)
        except Exception:  # berkas hilang atau rusak: mesin tetap jalan dengan karakter biasa
            _simpan[p] = None
    return _simpan[p]


def rapikan_gambar(g):
    """Setelan gambar yang aman, atau None kalau gambar depannya tidak ada."""
    if not isinstance(g, dict) or not isinstance(g.get('depan'), dict) or not muat('depan'):
        return None
    o = {'aksen': _hex(g.get('aksen'), '#1d9e75')}
    for n in ('depan', 'samping'):
        q = g.get(n); s = muat(n) if isinstance(q, dict) else None
        if not s:
            continue
        w, m, e = {'r': s.get_width() / s.get_height()}, q.get('mulut'), q.get('mata')
        if isinstance(m, dict):
            w['mulut'] = {'x': _angka(m.get('x'), 0, 1, .5), 'y': _angka(m.get('y'), 0, 1, .4), 's': _angka(m.get('s'), .01, .2, .05), 'w': _hex(m.get('w'), '#ffffff')}
        if isinstance(e, dict) and isinstance(e.get('p'), list):
            p = [(_angka(v[0], 0, 1, .5), _angka(v[1], 0, 1, .3)) for v in e['p'][:2] if isinstance(v, (list, tuple)) and len(v) == 2]
            if p:
                w['mata'] = {'p': p, 's': _angka(e.get('s'), .008, .15, .04), 'w': _hex(e.get('w'), '#ffffff')}
        o[n] = w
    return o


def ukuran(q):
    """Ukuran kepala dan badan setara figur, supaya kamera, efek, dan teks tetap pas."""
    h = T * min(1, 1 / q['r'])
    y = sum(p[1] for p in q['mata']['p']) / len(q['mata']['p']) + .02 if q.get('mata') else q['mulut']['y'] - .08 if q.get('mulut') else .28
    y = min(.6, max(.1, y)); k = min(.36 * T, max(.12 * T, h * y / 1.03))
    return {'kepala': k, 'tinggi': max(10, (h * (1 - y) - .82 * k) / 1.75), 'lebar': min(40, max(16, h * q['r'] * .3))}


def gerak(aksi, t):
    """(x, y, putar, lentur, tegak). x, y, lentur dalam bagian tinggi; tegak = regangan ke atas."""
    s, k = math.sin, math.cos
    if aksi == 'talk':
        return 0, -abs(s(t * 5)) * .012, .012 * s(t * 2.5), .05 * s(t * 2.5), 1 + .018 * s(t * 10)
    if aksi in ('walk', 'run'):
        f, a = (7, .6) if aksi == 'walk' else (12, 1); q = s(t * f)
        return 0, -abs(k(t * f)) * .06 * a, .1 * q * a + (.02 if aksi == 'walk' else .1), -.05 * q * a, 1 + .05 * a * (abs(k(t * f)) - .5)
    if aksi in ('jump', 'celebrate'):
        q = abs(s(t * (3.4 if aksi == 'jump' else 5))); g = max(0, 1 - q * 4)
        return 0, -q * (.32 if aksi == 'jump' else .15), .05 * s(t * 5) * q, .04 * s(t * 5), 1 + .07 * q - .16 * g
    if aksi == 'fall':
        q = min(1, t * 1.6); return -.23 * q, -.055 * q, 1.25 * q * q, .06 * q * s(t * 9) / (1 + t * 3), 1
    if aksi == 'facepalm':
        return 0, 0, .03, .13 + .012 * s(t * 3), .955
    if aksi == 'shrug':
        q = .5 + .5 * s(t * 3); return 0, 0, .05, .05, .97 + .06 * q
    if aksi == 'point':
        q = max(0, s(t * 5)); return .03 * q, 0, .02, .1 + .06 * q, 1 + .02 * q
    if aksi == 'dance':
        q = s(t * 6); return .05 * q, -abs(k(t * 6)) * .05, .08 * q, -.16 * q, 1 + .05 * k(t * 12)
    if aksi == 'shiver':
        return .015 * s(t * 46), 0, 0, .01 * s(t * 39), .975
    if aksi == 'type':
        return 0, -abs(s(t * 9)) * .008, .02, .05 + .01 * s(t * 17), .985
    if aksi == 'sit':
        return 0, 0, 0, .02 * s(t * 1.6), .95 + .008 * s(t * 2.6)
    if aksi == 'sleep':
        return 0, 0, 0, 0, 1 + .012 * s(t * 2)
    return 0, 0, 0, .018 * s(t * 1.6), 1 + .012 * s(t * 2.6)


def _tambal(c, x, y, rx, ry, w):
    """Menutup mulut atau mata asli dengan warna sekitarnya, tepinya memudar."""
    g = cairo.RadialGradient(0, 0, .74, 0, 0, 1); g.add_color_stop_rgba(0, *w, 1); g.add_color_stop_rgba(1, *w, 0)
    c.save(); c.translate(x, y); c.scale(max(rx, .01), max(ry, .01)); c.set_source(g); c.arc(0, 0, 1, 0, math.tau); c.fill(); c.restore()


def gambar(ctx, x, lantai, skala, C, expr='happy', t=0.0, aksi='idle', balik=False, bawa=None, mulut=None, papan='', kasur=True, coret=False):
    from figur import Lapis, garis, kertas_teks, poli
    from latar import barang
    G = C['gambar']; n = 'samping' if aksi in ('walk', 'run') and not papan and 'samping' in G else 'depan'
    q, img = G[n], muat(n); h = T * min(1, 1 / q['r']); w = h * q['r']
    dx, dy, rot, lentur, sy = gerak(aksi, t); bicara = mulut[1] if mulut else 0
    sy += .022 * bicara; sx = 1 + (1 - sy) * .7
    ctx.save(); ctx.translate(x, lantai); ctx.scale(-skala if balik else skala, skala)
    if aksi == 'sleep':
        ctx.translate(h * .06, -w * .42); ctx.rotate(-math.pi / 2)
    ctx.translate(dx * h, dy * h); ctx.rotate(rot); ctx.scale(sx, sy)
    geser = lambda v: lentur * h * v ** 1.7  # v = 0 di kaki, 1 di puncak kepala
    titik = lambda a, b: ((a - .5) * w + geser(1 - b), (b - 1) * h)
    iw, ih, N = img.get_width(), img.get_height(), 18
    pola = cairo.SurfacePattern(img); pola.set_filter(cairo.FILTER_GOOD)
    for i in range(N):
        v0, v1 = i / N, (i + 1) / N; g0, g1 = geser(v0), geser(v1); m = (g1 - g0) / (h / N)
        ctx.save(); ctx.transform(cairo.Matrix(1, 0, -m, 1, g0 - m * v0 * h, 0))
        ctx.rectangle(-w / 2 - 2, -v1 * h - (.6 if i < N - 1 else 2), w + 4, h / N + (.6 if i < N - 1 else 2) + (2 if i == 0 else 0)); ctx.clip()
        ctx.translate(-w / 2, -h); ctx.scale(w / iw, h / ih); ctx.set_source(pola); ctx.paint(); ctx.restore()
    L = Lapis(ctx, 0, False); m, e = q.get('mulut'), q.get('mata')
    if e:
        s = e['s'] * h; kedip = (t % 3.4) > 3.28 and expr not in ('shock', 'panic'); tutup = kedip or aksi == 'sleep' or expr == 'sleepy'
        for i, (a, b) in enumerate(e['p']):
            ex, ey = titik(a, b); arah = 1 if len(e['p']) == 1 or i else -1
            if expr == 'love':
                _tambal(ctx, ex, ey, s * 1.7, s * 1.95, _rgb(e['w'])); z = s * 1.15 * (1 + .12 * math.sin(t * 7))
                L.isi(lambda c, x=ex, y=ey, z=z: (c.move_to(x, y + z * .8), c.curve_to(x - z * 1.5, y - z * .3, x - z * .6, y - z * 1.2, x, y - z * .35),
                                                 c.curve_to(x + z * .6, y - z * 1.2, x + z * 1.5, y - z * .3, x, y + z * .8)), MERAH, False)
            elif tutup:
                _tambal(ctx, ex, ey, s * 1.7, s * 1.95, _rgb(e['w'])); L.tali(garis(ex - s, ey, ex + s, ey, 0, s * .8), INK, max(1.6, s * .34), False)
            by = ey - s * 2
            al = {'angry': (-.45, .45), 'sad': (.4, -.4), 'cry': (.4, -.4), 'panic': (.4, -.4), 'shock': (-.5, -.5), 'confused': (-.5, -.5) if arah > 0 else (.4, .4)}.get(expr)
            if al:  # alis: sisi luar, sisi dalam
                L.tali(garis(ex + arah * s * 1.1, by + al[0] * s, ex - arah * s * 1.1, by + al[1] * s), INK, max(1.6, s * .4), False)
            if expr == 'cry':
                k = (t * 1.4 + (.5 if i else 0)) % 1; L.bulat(ex + arah * s * .5, ey + s + h * .16 * k, s * .42, s * .62, BIRU, False)
    if m and (bicara > .1 or expr in ('shock', 'panic')) and aksi != 'sleep':
        mx, my = titik(m['x'], m['y']); s = m['s'] * h; a, b, gigi = mulut if bicara > .1 else (.7, .7 if expr == 'shock' else .45, False)
        _tambal(ctx, mx, my, s * 1.7, s * 1.6, _rgb(m['w'])); rx, ry = s * .92 * a, s * 1.05 * b
        L.bulat(mx, my + ry * .2, rx, ry, GELAP, False)
        if gigi and b > .3:
            L.isi(lambda c: (c.save(), c.translate(mx, my + ry * .2), c.scale(rx * .92, ry * .92), c.arc(0, 0, 1, math.pi + .5, -.5), c.close_path(), c.restore()), WHITE, False)
        if b > .55:
            L.bulat(mx, my + ry * .78, rx * .6, ry * .34, LIDAH, False)
    k = C['kepala']; kx, ky = titik(.5, 0); px = min(kx + w * .42, kx + k * 1.35); py = -h + k * .1
    if expr in ('shock', 'confused'):  # tanda perasaan di samping kepala, terbaca walau mata dan mulut tidak ditandai
        z = k * .2; px2 = px + z * 1.2; g = 1.5 * math.sin(t * 6)
        if expr == 'shock':
            L.isi(poli((px2 - z * .32, py - z * 1.5 + g), (px2 + z * .42, py - z * 1.5 + g), (px2 + z * .2, py + z * .5 + g), (px2 - z * .12, py + z * .5 + g)), MERAH, False); L.bulat(px2, py + z * 1.1 + g, z * .3, z * .3, MERAH, False)
        else:
            L.tali(lambda c: (c.move_to(px2 - z * .6, py - z * .8 + g), c.curve_to(px2 - z * .6, py - z * 2 + g, px2 + z * 1.1, py - z * 1.9 + g, px2 + z * .7, py - z * .7 + g), c.curve_to(px2 + z * .5, py - z * .2 + g, px2, py - z * .1 + g, px2, py + z * .45 + g)), INK, z * .5, False)
            L.bulat(px2, py + z * 1.25 + g, z * .3, z * .3, INK, False)
    elif expr == 'angry':
        z = k * .17 * (1 + .1 * math.sin(t * 9))
        for i in range(4):
            r = i * math.pi / 2 + .4; u, v = math.cos(r), math.sin(r); L.tali(garis(px + z * (u * .35 - v), py + z * (v * .35 + u), px + z * (u - v * .35), py + z * (v + u * .35), -z * v * .1 - z * u * .3, z * u * .1 - z * v * .3), MERAH, z * .42, False)
    elif expr == 'panic':
        for i in (0, 1):
            g = (t * 1.1 + i * .5) % 1; L.bulat(px + k * (.1 + .22 * i), py + k * (.1 + .5 * g), k * .075, k * .12, BIRU, False)
    elif expr in ('sad', 'cry') and not e:
        L.bulat(px - k * .1, py + k * (.5 + .2 * math.sin(t * 2)), k * .09, k * .14, BIRU, False)
    if aksi == 'type' and not papan:
        barang(L, 'laptop', w * .3, -h * .16, 1.15, t, coret)
    elif bawa in ('phone', 'coffee', 'wallet', 'money') and aksi in ('idle', 'talk', 'sit', 'walk', 'shrug', 'point') and not papan:
        barang(L, bawa, w * .47, -h * .22 + 2 * math.sin(t * 3), 1.15, t, coret)
    L.gambar()
    if papan:  # papan tulisan di depan badan bagian bawah
        L = Lapis(ctx, C['garis'], C['gaya'] == 'kertas'); pw = min(118, max(78, w * .95)); kertas_teks(L, C, papan, -pw / 2, -h * .28, pw, 37, 5); L.gambar()
    ctx.restore()
    if aksi == 'sleep':
        ctx.save(); ctx.translate(x, lantai); ctx.scale(skala, skala); ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for i in range(3):
            g = (t * .5 + i / 3) % 1; ctx.set_source_rgba(*INK, 1 - g); ctx.set_font_size(10 + 12 * g); ctx.move_to(-h * .8 + 20 * g, -w * .95 - 30 * g); ctx.show_text('z')
        ctx.restore()
