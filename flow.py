"""Mode Google Flow: mesin menulis cerita dan prompt, pembeli membuat klipnya di Google Flow, mesin merakit videonya.

python flow.py paket  -> kirim gambar acuan karakter dan prompt tiap adegan ke Telegram
python flow.py terima -> catat balasan (klip dan perintah), tentukan apakah sudah waktunya dirakit
python flow.py rakit  -> unduh klip, tambah suara, teks, musik, lalu kirim video jadi

Google Flow tidak punya API resmi, jadi klip dibuat manual oleh pembeli di akunnya sendiri.
Adegan yang klipnya tidak ada diisi animasi 2D, supaya video tetap jadi."""
import datetime
import glob
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
CATATAN = os.path.join(ROOT, 'flow', 'aktif.json')
MASUK = os.path.join(ROOT, 'flow', 'masuk')  # satu berkas per balasan
KUNCI = os.path.join(ROOT, 'flow', 'dirakit.txt')  # tanda sedang dirakit
API = os.environ.get('TG_API', 'https://api.telegram.org')
WIB = datetime.timezone(datetime.timedelta(hours=7))
BATAS_MB = 20  # batas unduh berkas untuk bot Telegram
TOLONG = '/status lihat klip yang kurang\n/ulang 3 buat prompt baru untuk adegan 3\n/jadi rakit sekarang, yang kurang diisi animasi\n/batal lewati video hari ini'

GAYA = {
    'mainan': 'polished 3D animation, smooth vinyl toy look, soft studio light, rich colours',
    'film': 'cinematic 3D animated film look, expressive lighting, shallow depth of field, detailed textures',
    'lempung': 'handmade stop-motion claymation, visible fingerprints in the clay, miniature set',
    'kain': 'stop-motion felt and wool puppets, stitched fabric textures, miniature cloth set',
    'gambar': 'clean flat 2D cartoon, bold simple shapes, smooth animation',
}
WAJAH = {'happy': 'happy, bright smile', 'shock': 'shocked, eyes wide open, jaw dropped', 'panic': 'panicking, sweating', 'sleepy': 'very sleepy, eyes half closed',
         'angry': 'annoyed, frowning', 'sad': 'sad, eyes looking down', 'smug': 'smug, with a half smile', 'cry': 'crying comically', 'love': 'completely in love, eyes sparkling',
         'confused': 'confused, one eyebrow raised'}
GERAK = {'idle': 'stands and reacts with the face', 'talk': 'gestures with both hands', 'sit': 'sits on a chair', 'walk': 'walks through the scene', 'run': 'runs in a hurry',
         'jump': 'jumps up and down', 'fall': 'trips and falls over in a funny, harmless way', 'facepalm': 'puts a hand over the face', 'shrug': 'shrugs', 'point': 'points at something off to the side',
         'dance': 'does a silly little dance', 'sleep': 'sleeps in bed under a blanket', 'shiver': 'shivers all over', 'type': 'types quickly on a laptop', 'celebrate': 'celebrates with both arms in the air'}
# ciri tetap, supaya tokoh pendukung tidak berganti orang di klip berikutnya
LAIN = {'boss': 'a strict middle-aged office boss with short black side-parted hair, square black glasses, a dark grey suit and a black tie', 'friend': 'a cheerful friend with a blue baseball cap, short curly black hair and an orange T-shirt', 'mom': 'a warm motherly woman with a brown bun, a purple dress and a white apron', 'cat': 'a small orange cat with a white belly'}
BENDA = {'alarm': 'a ringing alarm clock on a table', 'phone': 'a smartphone in the hand', 'wallet': 'a wallet in the hand', 'coffee': 'a cup of coffee in the hand', 'laptop': 'a laptop on a desk',
         'food': 'a plate of food on a table', 'money': 'some banknotes in the hand', 'clock': 'a big clock on the wall', 'bed': 'a cosy bed'}
SUASANA = {'impact': 'a sudden dramatic moment', 'speed': 'fast movement', 'sparkle': 'magical sparkles', 'rain': 'rain falling', 'idea': 'a glowing light bulb above the head', 'hearts': 'floating hearts',
           'stars': 'little stars spinning', 'fire': 'cartoon flames in the background'}
KAMERA = ('medium shot, slow push in', 'wide shot, gentle camera drift', 'low angle medium shot', 'medium close-up, almost static', 'wide shot, slow tracking move')


TULISAN = re.compile(r'\b(signs?|signboard|says|reads|reading|written|texts?|words?|letters?|captions?|subtitles?|logos?|labels?|labell?ed|title)\b', re.I)


try:
    RASIO = '16:9' if json.load(open(os.path.join(ROOT, 'channel.json'), encoding='utf-8')).get('layar') == 'horizontal' else '9:16'
except (OSError, ValueError, AttributeError):
    RASIO = '9:16'


def sekarang():
    return datetime.datetime.now(WIB)


def mesin():
    import daily_cartoon as D
    return D


def jumlah_klip(ch):
    try:
        return max(3, min(8, int((ch.get('flow') or {}).get('klip') or 5)))
    except (TypeError, ValueError, AttributeError):
        return 5


def bersih(t, n):
    return re.sub(r'\s+', ' ', re.sub(r'[<>"`]', '', str(t or ''))).strip()[:n]


def prompt_adegan(sc, i, gaya, ulang=0):
    """Prompt bahasa Inggris untuk satu klip. Dirakit dari kode adegan, ditambah kalimat bidikan dari Gemini kalau ada."""
    malam = 'night' in str(sc.get('setting')); tempat = bersih(str(sc.get('setting') or 'living room').replace('at night', ''), 40)
    p = [f'{"Horizontal 16:9" if RASIO == "16:9" else "Vertical 9:16"}, one continuous 8-second shot. Style: {GAYA.get(gaya, GAYA["mainan"])}.',
         'The main character is exactly the one in the attached reference image: same face, colours, proportions and clothes, redrawn in this style.' if i == 0 else
         'The attached references show the main character: the sheet and a finished shot from the same film. Match the finished shot exactly: same face, hair, clothes, colours, proportions and rendering style. Only the action, place and camera change.']
    produk = sc.get('other') == 'product'  # foto asli produk ditempel mesin di kanan, supaya bentuk dan labelnya tidak diubah AI
    if bersih(sc.get('shot'), 260) and not produk and not TULISAN.search(sc['shot']):  # bidikan yang meminta tulisan akan memunculkan huruf rusak di klip
        p.append('What happens: ' + bersih(sc['shot'], 260).rstrip('.') + '.')
    p.append(f'Place: {tempat}{", at night with warm lamps" if malam else ", bright daylight"}. The main character looks {WAJAH.get(sc.get("expression"), "happy")} and {GERAK.get(sc.get("action"), GERAK["idle"])}.')
    if sc.get('other') in LAIN:
        p.append(f'Also in the scene: {LAIN[sc["other"]]}, looking {WAJAH.get(sc.get("other_expression"), "calm")}.')
    if sc.get('prop') in BENDA:
        p.append(f'Visible object: {BENDA[sc["prop"]]}.')
    if sc.get('fx') in SUASANA:
        p.append(f'Mood: {SUASANA[sc["fx"]]}.')
    if produk:
        p.append('The main character stands in the left third of the frame, facing slightly right and presenting the empty space beside it. The right half of the frame stays completely empty: only plain floor and background, no objects, no product, no other characters.')
    p.append(f'Camera: {"medium-wide shot, static camera" if produk else KAMERA[(i + ulang) % len(KAMERA)]}. {"" if produk else "Keep the main character in the middle of the frame. "}Leave the top quarter of the frame empty: no faces or heads there, including other characters.')
    p.append('Nobody speaks: no dialogue, no voice-over, no singing, only soft ambient sound. No text, letters, subtitles, logos or watermarks.')
    return ' '.join(p)


# ------------------------------------------------------------ Telegram
def tg(token, metode, berkas=None, **data):
    for k in range(3):
        try:
            r = requests.post(f'{API}/bot{token}/{metode}', data=data, files=berkas, timeout=120)
            if r.status_code == 429:
                time.sleep(min(30, r.json().get('parameters', {}).get('retry_after', 3))); continue
            j = r.json()
            return j['result'] if j.get('ok') else {'galat': str(j.get('description'))[:200]}
        except (requests.RequestException, ValueError) as e:
            galat = type(e).__name__
            time.sleep(2 * (k + 1))
    return {'galat': galat}


def simpan(a):
    os.makedirs(os.path.dirname(CATATAN), exist_ok=True)
    json.dump(a, open(CATATAN, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def baca():
    try:
        return json.load(open(CATATAN, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def teks_adegan(a, i):
    s = a['naskah']['scenes'][i]
    acuan = '' if i == 0 else '\n<b>Pakai 2 acuan:</b> gambar tokoh dan hasil klip adegan 1.\n'
    acuan += '\n<b>Sisi kanan memang dikosongkan:</b> foto atau logomu ditempel mesin di situ.\n' if s.get('other') == 'product' else ''
    return (f'<b>Adegan {i + 1} dari {len(a["naskah"]["scenes"])}</b>\nNarasi: <i>{html.escape(str(s["say"]))}</i>\n{acuan}\n<pre>{html.escape(a["prompt"][i])}</pre>\n'
            f'Balas pesan ini dengan klipnya.')


# ------------------------------------------------------------ gambar acuan karakter
def gambar_acuan(karakter, keluar):
    """Lembar karakter berlatar polos: depan, samping, dan satu gaya bicara. Dipakai sebagai Ingredients di Flow."""
    sys.path.insert(0, os.path.join(ROOT, 'mesin2d'))
    import cairocffi as cairo
    import numpy as np
    from figur import karakter as gambar, rapikan
    from film import tinggi_tokoh
    C = rapikan(karakter); z = 640 / tinggi_tokoh(C); T = 1400; potong = []
    pose = [('idle', .4)] if C.get('gambar') and not C['gambar'].get('samping') else [('idle', .4), ('walk', .224), ('talk', .3)]
    for aksi, t in pose:  # tiap pose digambar sendiri dulu, lalu diukur, supaya topi lebar tidak saling menimpa
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, T, T); gambar(cairo.Context(s), T / 2, 1150, z, C, 'happy', 0, t, aksi); s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(T, T, 4)[..., 3] > 8; x = np.where(a.any(0))[0]; y = np.where(a.any(1))[0]; potong.append((s, x[0], y[0], x[-1] - x[0] + 1, y[-1] - y[0] + 1))
    k = min(1.4, 790 / max(p[4] for p in potong), (1540 - 50 * (len(pose) - 1)) / sum(p[3] for p in potong)); lebar = sum(p[3] for p in potong) * k; sela = (1600 - lebar) / (len(pose) + 1); x = sela
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 1600, 900); c = cairo.Context(s); c.set_source_rgb(.95, .95, .95); c.paint()
    for q, x0, y0, w, h in potong:
        c.save(); c.translate(x, 850 - (y0 + h) * k); c.scale(k, k); c.set_source_surface(q, -int(x0), 0); c.paint(); c.restore(); x += w * k + sela
    s.write_to_png(keluar); return keluar


# ------------------------------------------------------------ langkah 1: kirim paket
def naskah(D, n):
    """Naskah biasa, tapi jumlah adegannya pas dengan jumlah klip dan tiap adegan punya kalimat bidikan."""
    D.SC_MIN = D.SC_MAX = n; D.DURATION = n * 7; D.WORDS_MIN, D.WORDS_MAX = (n * 11, n * 15) if D.LANG == 'id' else (n * 14, n * 20); asli = D.build_prompt
    D.build_prompt = lambda *a: asli(*a) + (f'\nEXTRA RULES: exactly {n} scenes. Every "say" has {D.WORDS_MIN // n} to {D.WORDS_MAX // n} words, because each scene is one 8-second clip. Add one more field to every scene: '
                                            '"shot": one English sentence (15 to 30 words) that describes the visible action from start to end for a video generator. Describe only what is seen. '
                                            'No camera words, no spoken words. Never mention signs, labels, screens with text, writing or icons. "sign" is always empty. No brands, no real people. Call the host "the main character".')
    return D.ask_gemini(1, D.done_titles())[0]


def paket():
    D = mesin(); token, cid = D.TG, D.chat_id(); lama = baca()
    if not (token and cid):
        raise RuntimeError('Mode Flow butuh TELEGRAM_BOT_TOKEN dan TELEGRAM_CHAT_ID')
    terjadwal = 'schedule' in (os.environ.get('GITHUB_EVENT_NAME'), os.environ.get('SUMBER')); hari = str(sekarang().date())
    if lama and (lama['tanggal'] == hari and (lama['status'] == 'menunggu' or terjadwal) or terjadwal and lama['tanggal'] == os.environ.get('HARI_JATAH')):  # jadwal cadangan atau yang terlambat lewat tengah malam tidak mengirim dua kali
        print('Paket hari ini sudah dikirim.'); return
    w = sekarang(); n = jumlah_klip(D.CH); gaya = str((D.CH.get('flow') or {}).get('gaya') or 'mainan'); v = naskah(D, n) if not D.MOCK else contoh(n)
    v['scenes'] = v['scenes'] if len(v['scenes']) <= n else v['scenes'][:n - 1] + v['scenes'][-1:]  # kalau kelebihan, penutup cerita tetap ikut
    sys.path.insert(0, os.path.join(ROOT, 'mesin2d'))
    import produk
    produk.pilih(v['scenes'], bool(D.THEME == 'ad' and (D.PRODUCT['photos'] or D.PRODUCT['logo'])), D.JASA)
    a = {'status': 'menunggu', 'tanggal': str(sekarang().date()), 'naskah': v, 'prompt': [prompt_adegan(s, i, gaya) for i, s in enumerate(v['scenes'])], 'gaya': gaya, 'ulang': 0,
         'pesan': {}, 'klip': {}, 'offset': 0, 'coba': 0, 'batas': (w.replace(hour=22, minute=0) if w.hour < 16 else (w + datetime.timedelta(days=1)).replace(hour=12, minute=0)).strftime('%Y-%m-%dT%H:%M')}
    shutil.rmtree(MASUK, ignore_errors=True)
    if os.path.exists(KUNCI):
        os.remove(KUNCI)
    u = tg(token, 'getUpdates', offset=-1, timeout=0)  # pesan sebelum paket ini diabaikan
    a['offset'] = u[-1]['update_id'] + 1 if isinstance(u, list) and u else 0
    f = gambar_acuan(D.CHARACTER, os.path.join(tempfile.gettempdir(), 'acuan.png'))
    n = len(v['scenes'])
    with open(f, 'rb') as b:
        r = tg(token, 'sendDocument', {'document': ('acuan.png', b, 'image/png')}, chat_id=cid, parse_mode='HTML', caption=(
            f'🎬 <b>{html.escape(v["title"])}</b>\n\n1. Simpan gambar ini ke HP.\n2. Buka flow.google.com, pilih Video, lalu Ingredients. Unggah gambar ini.\n3. Atur: Veo 3.1 Lite, {RASIO}, 8 detik, 1 hasil.\n'
            f'4. Buat klip adegan 1 dulu sampai tokohnya pas.\n5. Untuk adegan lain, sertakan juga hasil klip adegan 1 sebagai acuan, supaya tokohnya tetap sama.\n6. Balas tiap pesan dengan klipnya.\n\n{n} klip = {n * 10} kredit. Akun gratis dapat 50 kredit sehari. Jam 21.00 sampai 24.00 WIB akun gratis sering tidak bisa membuat video.'))
    if 'galat' in r:
        raise RuntimeError('Telegram menolak gambar acuan: ' + r['galat'])
    for i in range(n):
        r = tg(token, 'sendMessage', chat_id=cid, parse_mode='HTML', text=teks_adegan(a, i))
        if 'galat' in r:
            raise RuntimeError('Telegram menolak pesan adegan: ' + r['galat'])
        a['pesan'][str(r['message_id'])] = i
    tg(token, 'sendMessage', chat_id=cid, text='Setelah semua klip masuk, videonya dirakit otomatis. Paling lambat ' + ('' if w.hour < 16 else 'besok ') + 'jam ' + a['batas'][-5:].replace(':', '.') + ' dirakit dengan klip yang ada, sisanya diisi animasi.\n\nPerintah:\n' + TOLONG)
    simpan(a); print('Paket terkirim:', v['title'], n, 'adegan')


# ------------------------------------------------------------ langkah 2: terima balasan
# Tiap balasan disimpan sebagai berkas sendiri di flow/masuk, jadi beberapa klip yang datang bersamaan tidak saling menimpa.
# Balasan datang dari situs (isian "pesan" pada workflow) atau, kalau situs tidak tersambung, dijemput lewat getUpdates.
def git(*a):
    return subprocess.run(['git', '-C', ROOT, '-c', 'user.name=video-bot', '-c', 'user.email=bot@users.noreply.github.com', *a], capture_output=True, text=True)


def ada_git():
    return os.environ.get('FLOW_GIT', '1') != '0' and git('remote').stdout.strip() != ''


def dorong(pesan):
    """Simpan folder flow ke repo. Kalau didahului Run lain, ambil dulu lalu ulangi."""
    if not ada_git():
        return True
    git('add', '-A', 'flow')
    if git('commit', '-q', '-m', pesan).returncode:
        return True
    for k in range(10):
        git('pull', '--rebase', '-q')
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return True
        time.sleep(random.uniform(.5, 2 + k))
    return False


def kejadian():
    """Semua balasan yang sudah tersimpan, urut waktu."""
    k = []
    for f in glob.glob(os.path.join(MASUK, '*.json')):
        try:
            k.append(json.load(open(f, encoding='utf-8')))
        except (OSError, ValueError):
            pass
    return sorted(k, key=lambda e: e['uid'])


def keadaan(a, daftar=None):
    """Catatan paket ditambah semua balasan. a['klip'], a['pesan'], dan a['prompt'] jadi yang terbaru."""
    a = json.loads(json.dumps(a)); n = len(a['naskah']['scenes']); a['jadi'] = False
    for e in kejadian() if daftar is None else daftar:
        a['offset'] = max(a.get('offset', 0), e['uid'] + 1); j = e['jenis']
        if j == 'klip':
            i = e.get('i'); kosong = [x for x in range(n) if str(x) not in a['klip']]; i = a['pesan'].get(e.get('balas') or '', i); i = (kosong[0] if kosong else None) if i is None else i
            if i is not None and i < n:
                a['klip'][str(i)] = e['berkas']
        elif j == 'ulang':
            a['prompt'][e['i']] = e['prompt']; a['klip'].pop(str(e['i']), None); a['pesan'][str(e['pesan'])] = e['i']; a['ulang'] += 1
        elif j == 'jadi':
            a['jadi'] = True
        elif j == 'batal':
            a['status'] = 'batal'
    a['kurang'] = [i + 1 for i in range(n) if str(i) not in a['klip']]
    a['siap'] = a['status'] == 'menunggu' and (a['jadi'] or not a['kurang'] or sekarang().strftime('%Y-%m-%dT%H:%M') >= a['batas']); return a


def urai(q, a, token, cid):
    """Satu pesan Telegram -> (kejadian atau None, kalimat balasan atau '')."""
    m = q.get('message') or {}; n = len(a['naskah']['scenes']); t = str(m.get('text') or m.get('caption') or '').strip(); d = m.get('document') or {}
    f = m.get('video') or m.get('animation') or (d if str(d.get('mime_type', '')).startswith('video/') else None); e = {'uid': q['update_id']}
    if f:
        if (f.get('file_size') or 0) > BATAS_MB * 1024 * 1024:
            return None, f'Klipnya lebih dari {BATAS_MB} MB. Kirim ulang sebagai video biasa, bukan berkas.'
        k = re.match(r'\D{0,10}([1-9])\b', t); k = int(k.group(1)) - 1 if k else None
        return dict(e, jenis='klip', berkas=f['file_id'], balas=str((m.get('reply_to_message') or {}).get('message_id') or ''), i=k if k is not None and k < n else None), ''
    if re.match(r'/(jadi|batal)\b', t):
        return dict(e, jenis=t[1:].split()[0].split('@')[0]), ''
    if re.match(r'/ulang\b', t):
        k = re.search(r'\d+', t); i = int(k.group()) - 1 if k else -1
        if not 0 <= i < n:
            return None, f'Tulis nomor adegannya, misalnya /ulang 2. Adegannya 1 sampai {n}.'
        u = a['ulang'] + 1; a['prompt'][i] = prompt_adegan(dict(a['naskah']['scenes'][i], shot='') if u % 2 else a['naskah']['scenes'][i], i, a['gaya'], u)
        r = tg(token, 'sendMessage', chat_id=cid, parse_mode='HTML', text=teks_adegan(a, i))
        return (dict(e, jenis='ulang', i=i, prompt=a['prompt'][i], pesan=r['message_id']), '') if 'message_id' in r else (None, 'Prompt barunya gagal dikirim. Coba /ulang sekali lagi.')
    return None, 'status' if t else ''


def ambil(token, cid, offset):
    """Pesan baru: dari situs kalau dibangunkan situs, selain itu dijemput dari Telegram."""
    p = os.environ.get('PESAN', '').strip()
    if p:
        q = json.loads(p); return [q] if isinstance(q.get('update_id'), int) else []
    u = tg(token, 'getUpdates', offset=offset, timeout=0, limit=100, allowed_updates='["message"]')  # kalau situs tersambung, Telegram menolak dan daftarnya kosong
    for q in u if isinstance(u, list) else []:
        q['asing'] = str(((q.get('message') or {}).get('chat') or {}).get('id')) != cid  # hanya pemilik bot yang dilayani
    return u if isinstance(u, list) else []


def kunci():
    """Hanya satu Run yang boleh merakit. Yang pertama berhasil mendorong berkas kunci yang menang."""
    for k in range(8):
        if ada_git():
            git('fetch', '-q', 'origin', 'main'); git('reset', '-q', '--hard', 'origin/main')
        a = baca()
        if os.path.exists(KUNCI) or not a or not keadaan(a)['siap']:
            return False
        open(KUNCI, 'w').write(os.environ.get('GITHUB_RUN_ID', '1') + '\n')
        if not ada_git():
            return True
        git('add', '-A', 'flow'); git('commit', '-q', '-m', 'mulai merakit')
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return True
        time.sleep(random.uniform(.3, 2))
    return False


def terima():
    """Catat balasan baru. Kembalikan True kalau Run ini yang bertugas merakit."""
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip(); cid = os.environ.get('TELEGRAM_CHAT_ID', '').strip(); a = baca(); langsung = bool(os.environ.get('PESAN', '').strip())
    if not a or not token:
        print('Belum ada paket.'); return False
    bilang = lambda t: tg(token, 'sendMessage', chat_id=cid, text=t)
    if a['status'] != 'menunggu':
        if langsung:
            bilang('Belum ada video yang menunggu klip. Prompt berikutnya dikirim sesuai jadwalmu.')
        print('Tidak ada paket yang menunggu.'); return False
    if os.path.exists(KUNCI):
        if langsung:
            bilang('Videonya sedang dirakit, tunggu beberapa menit.')
        print('Sedang dirakit Run lain.'); return False
    k = keadaan(a); baru, ucap, lihat = [], [], False
    for q in ambil(token, cid, k['offset']):
        e, t = (None, '') if q.get('asing') else urai(q, k, token, cid); e = e or (None if langsung else {'uid': q['update_id'], 'jenis': 'lewat'})  # yang dijemput dicatat semua, supaya tidak dibaca dua kali
        lihat = lihat or t == 'status'; ucap += [t] if t and t != 'status' else []
        if e:
            baru.append(e); os.makedirs(MASUK, exist_ok=True); json.dump(e, open(os.path.join(MASUK, f"{e['uid']}.json"), 'w', encoding='utf-8'), ensure_ascii=False); k = keadaan(a)
    if baru and not dorong('balasan telegram'):
        bilang('Klipnya belum tersimpan. Kirim ulang sebentar lagi.'); return False
    k = keadaan(baca())
    if k['status'] == 'batal':
        k['status'] = 'batal'; tutup(k); dorong('dilewati'); bilang('Oke, video hari ini dilewati.'); return False
    rakit = kunci() if k['siap'] else False; urut = lambda x: ', '.join(map(str, sorted(set(x)))); milik = {e['uid'] for e in baru}; nomor = []
    for e in kejadian():  # nomor adegan untuk klip yang baru masuk
        if e['uid'] in milik and e['jenis'] == 'klip':
            nomor += [int(i) + 1 for i, b in k['klip'].items() if b == e['berkas']]
    if nomor:
        ucap.insert(0, f'Klip adegan {urut(nomor)} diterima.')
    if rakit:
        ucap.append(('Semua klip lengkap. ' if not k['kurang'] else f"Adegan {urut(k['kurang'])} belum ada klipnya, jadi diisi animasi. ") + 'Videonya sedang dirakit, tunggu beberapa menit.')
    elif (nomor or lihat or ucap) and k['kurang']:
        ucap.append(f"Masih kurang adegan {urut(k['kurang'])}.")
    if lihat:
        ucap.append('\nPerintah:\n' + TOLONG)
    if ucap:
        bilang('\n'.join(ucap))
    print('klip', sorted(k['klip']), 'kurang', k['kurang'], 'rakit', rakit); return rakit


def tutup(a):
    """Tulis catatan akhir dan bersihkan balasan yang sudah dipakai."""
    simpan({x: y for x, y in a.items() if x not in ('jadi', 'kurang', 'siap')}); shutil.rmtree(MASUK, ignore_errors=True)
    if os.path.exists(KUNCI):
        os.remove(KUNCI)


# ------------------------------------------------------------ langkah 3: rakit
def info(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration:format=duration', '-of', 'json', p], capture_output=True, text=True)
    j = json.loads(r.stdout or '{}'); s = j.get('streams') or []; v = [x for x in s if x.get('codec_type') == 'video']
    if not v:
        raise ValueError('bukan video')
    return float(v[0].get('duration') or j['format']['duration']), any(x.get('codec_type') == 'audio' for x in s)


def pelukis_klip(klip):
    """Pembuat gambar untuk film.build: adegan yang punya klip memakai klipnya, sisanya animasi 2D."""
    import cairocffi as cairo
    import film

    def siapkan(scenes, C, log):
        alir = {}; wr = film.rgb(C['baju']); W, H = film.W, film.H

        def buka(si, dur):
            p, L = klip[si]; k = min(1.4, max(1, dur / max(.5, L - .05)))  # klip lebih pendek dari narasi: diperlambat sedikit, sisanya gambar terakhir ditahan
            return subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', p, '-an', '-vf', f'setpts={k:.4f}*(PTS-STARTPTS),fps={film.FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1',
                                     '-f', 'rawvideo', '-pix_fmt', 'bgr0', '-'], stdout=subprocess.PIPE)

        def lukis(ctx, sc, si, t, gt, nama, awal=None):
            if si not in klip:
                return film.gambar(ctx, sc, si, t, gt, nama, awal)
            if si not in alir:
                sc['_judul'] = 2.4
                alir[si] = [buka(si, sc['_dur']), None]
            b = alir[si][0].stdout.read(W * H * 4)
            if len(b) == W * H * 4:
                alir[si][1] = bytearray(b)
            if alir[si][1] is None:
                raise RuntimeError(f'klip adegan {si + 1} tidak terbaca')
            s = cairo.ImageSurface.create_for_data(alir[si][1], cairo.FORMAT_RGB24, W, H); ctx.save()
            if awal is not None and t < .28 and sc['_masuk']:
                q = 1 - film.lembut(t / .28); ctx.set_source_surface(awal, -W * (1 - q), 0); ctx.paint(); ctx.translate(W * q, 0); ctx.rectangle(0, 0, W, H); ctx.clip()
            ctx.set_source_surface(s, 0, 0); ctx.paint(); film.tulisan(ctx, sc, C['gaya'], wr, t, nama); ctx.restore()
            if t + 1.5 / film.FPS >= sc['_dur']:
                alir[si][0].kill(); alir[si][0].stdout.close(); alir[si][0].wait()
        return lukis
    return siapkan


def rakit():
    import numpy as np
    D = mesin(); import film
    a = baca(); token, cid = D.TG, D.chat_id()
    if not a or a['status'] != 'menunggu':
        print('Tidak ada yang dirakit.'); return
    a['coba'] = a.get('coba', 0) + 1; a['status'] = 'gagal' if a['coba'] >= 3 else 'menunggu'; simpan(a); os.path.exists(KUNCI) and os.remove(KUNCI)  # kalau gagal boleh dicoba lagi, paling banyak 3 kali
    a = keadaan(a)
    v, klip, suara, buruk = a['naskah'], {}, {}, []; tmp = tempfile.mkdtemp()
    for k, fid in a['klip'].items():
        i = int(k); p = os.path.join(tmp, f'{i}.mp4')
        try:
            f = tg(token, 'getFile', file_id=fid); r = requests.get(f'{API}/file/bot{token}/{f["file_path"]}', timeout=180); r.raise_for_status(); open(p, 'wb').write(r.content); L, ada = info(p); klip[i] = (p, L)
            if ada:
                x = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-ac', '1', '-ar', str(film.SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32); m = np.abs(x).max() if len(x) else 0
                if m > .01:
                    suara[i] = x / m
        except Exception as e:
            print('klip', i + 1, 'gagal:', D.scrub(type(e).__name__)); klip.pop(i, None); buruk.append(i + 1)
    v.update(voice=D.VOICE, brand=D.BRAND, character=D.CHARACTER, mood=D.MOOD, product=D.PRODUCT if D.THEME == 'ad' else None); [q.update(huruf_asli=D.THEME == 'belajar') for q in v['scenes']]; os.makedirs(D.OUT, exist_ok=True)
    path = film.build(v, D.OUT, log=D.log, tts=D.fake_tts if D.MOCK else D.pick_tts(), pelukis=pelukis_klip(klip), suara_klip=suara)
    yt = D.yt_status(path, v, 1); D.tg_video(cid, path, f'🎬 {D.BRAND}\n' + (yt + '\n' if yt else '') + (f'Klip adegan {", ".join(map(str, sorted(buruk)))} rusak, jadi diisi animasi.\n' if buruk else '') + f"\n{v['title']}\n\n{v.get('description', '')}\n{v.get('hashtags', '')}")
    a['status'] = 'selesai'; a['naskah'] = {'title': v['title'], 'scenes': [{k: s.get(k) for k in s if not k.startswith('_')} for s in v['scenes']]}; tutup(a)
    if not D.MOCK:
        with open(D.DONE, 'a', encoding='utf-8') as f:
            f.write(v['title'].strip() + '\n')
    print('Video:', path)


def contoh(n):
    v = json.load(open(os.path.join(ROOT, 'mesin2d', 'contoh.json'), encoding='utf-8')); v['scenes'] = v['scenes'][:n]; return v


if __name__ == '__main__':
    pilih = sys.argv[1] if len(sys.argv) > 1 else 'paket'
    try:
        if pilih == 'terima':
            siap = terima()
            if os.environ.get('GITHUB_OUTPUT'):
                open(os.environ['GITHUB_OUTPUT'], 'a').write(f'rakit={"ya" if siap else "tidak"}\n')
        else:
            {'paket': paket, 'rakit': rakit}[pilih]()
    except Exception as e:
        if pilih == 'terima':  # langkah ringan: jangan memuat mesin video, jangan mencetak isi galat
            print('Terima gagal:', type(e).__name__); sys.exit(1)
        D = mesin(); D.log('GAGAL:', D.err(e)); D.tg_text(D.chat_id(), f'❌ {D.BRAND}: {D.err(e)}' + ('\nKetik /jadi untuk mencoba merakit lagi.' if pilih == 'rakit' else '')); sys.exit(1)  # tanpa jejak galat, supaya token tidak ikut tercetak
