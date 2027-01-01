"""Foto produk dan logo usaha asli di video iklan. Digambar di atas adegan, jadi sama untuk 2D, 3D, dan klip Google Flow.
Gambarnya tidak pernah diubah oleh AI: bentuk, warna, dan tulisannya persis seperti yang diunggah."""
import math
import os

import cairocffi as cairo
import numpy as np

from latar import LANTAI, WHITE, huruf, rrect

FOLDER = os.environ.get('PRODUK_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'produk')
X, LEBAR, TINGGI = 800, 440, 600  # titik tengah dan ruang paling besar


def _butuh_gelap(a):
    """Benar kalau logonya hilang di papan putih: pinggirnya putih, dan bukan stiker penuh yang gambarnya ada di dalam."""
    isi = a[..., 3] > 128; putih = isi & (a[..., :3].mean(axis=2) > 200)
    if not isi.any():
        return False
    y, x = np.where(isi); penuh = isi.sum() / ((y.max() - y.min() + 1) * (x.max() - x.min() + 1))
    if penuh > .6 and (isi & ~putih).sum() > .06 * isi.sum():
        return False
    t = max(2, round(max(isi.shape) * .012)); luar = np.pad(isi, t); inti = luar.copy()
    for g in range(1, t + 1):
        for sumbu in (0, 1):
            inti &= np.roll(luar, g, sumbu) & np.roll(luar, -g, sumbu)
    return bool(putih[isi & ~inti[t:-t, t:-t]].mean() > .4)


def muat(produk, log=print, daftar=None):
    """[{s, w, h, potong, terang}] dari folder produk. Foto yang rusak dilewati."""
    from PIL import Image
    hasil = []
    for q in (((produk or {}).get('photos') or [])[:3] if daftar is None else daftar):
        try:
            g = Image.open(os.path.join(FOLDER, os.path.basename(str(q['file'])))).convert('RGBA'); a = np.asarray(g).astype(np.float32); a[..., :3] *= a[..., 3:] / 255
            terang = _butuh_gelap(a)
            b = bytearray(np.ascontiguousarray(a[..., [2, 1, 0, 3]].round().astype(np.uint8)).tobytes())
            hasil.append({'s': cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, g.width, g.height), 'w': g.width, 'h': g.height, 'potong': bool(q.get('potong')), 'terang': terang, '_b': b})
        except Exception as e:
            log('foto produk dilewati:', type(e).__name__)
    return hasil


def muat_logo(produk, log=print):
    l = (produk or {}).get('logo')
    a = muat(None, log, [l]) if isinstance(l, dict) and l.get('file') else []
    return dict(a[0], logo=True) if a else None


def pilih(scenes, boleh=True, jasa=False):
    """Tentukan adegan yang menampilkan produk. Aman dipanggil dua kali (saat paket Flow dibuat dan saat dirakit)."""
    ada = [s for s in scenes if str(s.get('other') or '').lower().strip() == 'product']
    if not boleh or not scenes:
        for s in ada:
            s['other'] = 'none'
        return []
    if not ada:  # penulis naskah lupa: pakai paruh kedua cerita
        ada = scenes[len(scenes) // 2:]
    if scenes[-1] not in ada:
        ada.append(scenes[-1])
    ada = [s for s in scenes if any(s is a for a in ada)]
    for i, s in enumerate(ada):
        s['other'], s['sign'] = 'product', ''
        if str(s.get('prop')).lower() in ('food', 'laptop', 'alarm', 'bed', 'clock'):
            s['prop'] = 'none'
        if str(s.get('action')).lower() in ('sleep', 'type', 'fall', 'walk', 'run', 'sit'):
            s['action'] = 'point' if i % 2 == 0 else 'talk'
    if len({str(s.get('setting') or '').replace(' at night', '').strip() for s in scenes}) == 1 and len(ada) < len(scenes):
        for s in ada:  # semua adegan di satu tempat: produknya dikenalkan di toko (jasa di jalan), supaya gambarnya berganti
            s['setting'] = ('street' if 'street' not in str(s.get('setting')) else 'living room') if jasa else 'shop' if 'shop' not in str(s.get('setting')) else 'living room'
    return ada


def pasang(scenes, produk, log=print):
    """Bagi foto bergantian ke adegan produk. Dipanggil sebelum adegan disiapkan."""
    foto, logo, jasa = muat(produk, log), muat_logo(produk, log), (produk or {}).get('kind') == 'jasa'
    ada = pilih(scenes, bool(foto or logo), jasa); urut = [id(s) for s in scenes]; n = len(ada)
    if logo and (jasa or not foto):  # jasa: dibuka dan ditutup dengan logo, hasil kerjanya di tengah
        tampil = [logo if i in (0, n - 1) or not foto else foto[(i - 1) % len(foto)] for i in range(n)]
    else:
        tampil = [foto[i % len(foto)] for i in range(n)]
    if logo:
        for s in scenes:
            s['_logo'] = logo
    for i, s in enumerate(ada):
        s['_foto'] = tampil[i]; k = urut.index(id(s))
        s['_fotobaru'] = k == 0 or scenes[k - 1].get('_foto') is not s['_foto']
    if ada:
        ada[-1]['_harga'] = str((produk or {}).get('price') or '').strip()[:24]


def gambar(ctx, sc, gaya, wr, t, kecil=False):
    """kecil: di klip Google Flow posisi tokohnya tidak pasti, jadi fotonya lebih kecil dan lebih ke tepi."""
    f = sc.get('_foto')
    if not f:
        return
    m = pantul((t - .2) / .4) if sc.get('_fotobaru') else 1
    if m < .02:
        return
    lo, k = f.get('logo'), min(LEBAR / f['w'], TINGGI / f['h'])
    if lo:
        k = min(320 / f['w'], 320 / f['h']) if f['potong'] else min(400 / f['w'], 400 / f['h'])
    w, h = f['w'] * k, f['h'] * k; iw, ih = w, h
    if lo and f['potong']:  # logo tanpa latar diberi papan, warnanya mengikuti terang gelapnya logo
        w, h = max(w + 80, 300), max(h + 80, 240)
    alas = LANTAI - 46; z = .74 if kecil else 1; ayun = 7 * math.sin(t * 2.2)
    ctx.save(); ctx.translate(X + (70 if kecil else 0), alas); ctx.scale(m * z, m * z)
    r = cairo.RadialGradient(0, -h / 2, 30, 0, -h / 2, 390); r.add_color_stop_rgba(0, 1, 1, 1, .75); r.add_color_stop_rgba(1, 1, 1, 1, 0); ctx.set_source(r); ctx.arc(0, -h / 2, 390, 0, 2 * math.pi); ctx.fill()
    # panggung kecil dengan warna baju tokoh
    for y, c in ((26, tuple(v * .72 for v in wr)), (0, wr)):
        ctx.save(); ctx.translate(0, y); ctx.scale(1, .17); ctx.arc(0, 0, 225, 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgb(*c); ctx.fill()
    ctx.save(); ctx.scale(1, .15); ctx.arc(0, 0, min(200, w * .46), 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgba(0, 0, 0, .28); ctx.fill()
    ctx.translate(0, -14 + min(0, ayun))
    if lo:
        rrect(ctx, -w / 2 - 12, -h - 12, w + 24, h + 24, 44); ctx.set_source_rgb(*(wr if f['potong'] else WHITE)); ctx.fill(); rrect(ctx, -w / 2, -h, w, h, 34)
        ctx.set_source_rgb(*((.14, .14, .17) if f['potong'] and f['terang'] else WHITE)); ctx.fill_preserve(); ctx.clip(); ctx.translate(0, -(h - ih) / 2)
    elif not f['potong']:  # foto dengan latarnya: dibingkai putih
        ctx.rotate(-.03); rrect(ctx, -w / 2 - 16, -h - 16, w + 32, h + 32, 30); ctx.set_source_rgb(*WHITE); ctx.fill(); rrect(ctx, -w / 2, -h, w, h, 18); ctx.clip()
    ctx.translate(-iw / 2, -ih); ctx.scale(k, k); ctx.set_source_surface(f['s'], 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST if k < 1 else cairo.FILTER_GOOD); ctx.paint(); ctx.restore()
    if sc.get('_harga'):
        q = pantul((t - .7) / .35)
        if q > .02:
            u = 50; huruf(ctx, gaya, u); e = ctx.text_extents(sc['_harga'])
            while e[2] > 300 and u > 24:
                u -= 3; huruf(ctx, gaya, u); e = ctx.text_extents(sc['_harga'])
            ctx.save(); ctx.translate(X + 14, alas - h * z - (62 if lo else 34)); ctx.scale(q, q); ctx.rotate(-.05); b = e[2] + 64; rrect(ctx, -b / 2, -46, b, 92, 46); ctx.set_source_rgb(*WHITE); ctx.fill_preserve(); ctx.set_source_rgb(*wr); ctx.set_line_width(7); ctx.stroke()
            ctx.move_to(-e[2] / 2 - e[0], -e[1] - e[3] / 2); ctx.set_source_rgb(.17, .17, .16); ctx.show_text(sc['_harga']); ctx.restore()


def lencana(ctx, f, x, y, u=52):
    """Logo kecil di samping nama channel. (x, y) = tengah, u = sisi kotaknya."""
    d = u * (.8 if f['potong'] else 1); k = min(d / f['w'], d / f['h'])
    ctx.save(); rrect(ctx, x - u / 2, y - u / 2, u, u, u * .28); ctx.set_source_rgb(*((.14, .14, .17) if f['potong'] and f['terang'] else WHITE)); ctx.fill_preserve(); ctx.clip()
    ctx.translate(x - f['w'] * k / 2, y - f['h'] * k / 2); ctx.scale(k, k); ctx.set_source_surface(f['s'], 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST); ctx.paint(); ctx.restore()


def pantul(x, s=1.6):
    x = min(1, max(0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
