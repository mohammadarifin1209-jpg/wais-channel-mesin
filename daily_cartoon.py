"""Mode animasi 2D: Gemini menulis naskah sesuai niche -> mesin2d/film.py merender -> Telegram.

Env: GEMINI_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, VIDEOS (default dari channel.json),
MOCK=1 untuk uji tanpa Gemini/suara.
"""
import datetime
import json
import os
import random
import re
import sys
import time

import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'mesin2d'))
import film  # noqa: E402
import hasil  # noqa: E402
import serial  # noqa: E402
import dongeng  # noqa: E402
import pemeran  # noqa: E402

engine = film  # pembuat video; daftar ekspresi, benda, dan gerak selalu dari film

try:
    CH = json.load(open(os.path.join(ROOT, 'channel.json'), encoding='utf-8'))
except Exception:
    CH = {}
BRAND = (os.environ.get('CHANNEL_NAME') or CH.get('brand') or 'My Channel').strip()
NICHE = str(CH.get('niche') or 'relatable everyday life').strip()
CATS = [str(c) for c in (CH.get('categories') or [NICHE])]
THEMES = ('humor', 'edu', 'belajar', 'ad', 'story', 'serial')
THEME = str(CH.get('theme') or 'humor').lower()
if THEME not in THEMES:
    THEME = 'humor'
TINGKAT = CH.get('level') if CH.get('level') in ('anak', 'remaja', 'umum') else 'umum'  # belajar, serial, dan cerita dari dongeng
ANAK = THEME in ('belajar', 'serial', 'story') and TINGKAT == 'anak'
try:
    DURATION = max(20, min(90, int(CH.get('duration') or 30)))
except (TypeError, ValueError):
    DURATION = 30
LAJU = (1.65, 1.95) if str(CH.get('language') or 'en').lower() == 'id' else (2.3, 3.0)  # kata per detik termasuk jeda. Suara Gemini berbahasa Indonesia terukur lebih pelan daripada Kokoro
WORDS_MIN, WORDS_MAX = int(DURATION * LAJU[0]), int(DURATION * LAJU[1])
SC_MIN = max(4, round(DURATION / 6))
SC_MAX = max(SC_MIN + 1, round(DURATION / 4.5))
CHARACTER = CH.get('character') if isinstance(CH.get('character'), dict) else {}
if str(CH.get('render') or '2d').lower() == '3d' and not CHARACTER.get('gambar'):  # gambar unggahan hanya bisa 2D
    sys.path.insert(0, os.path.join(ROOT, 'mesin3d'))
    import film3d as engine  # noqa: E402,F811
    DURATION = min(DURATION, 60); WORDS_MIN, WORDS_MAX = int(DURATION * LAJU[0]), int(DURATION * LAJU[1])  # render 3D jauh lebih lama
    SC_MIN = max(4, round(DURATION / 6)); SC_MAX = max(SC_MIN + 1, round(DURATION / 4.5))
MOOD = CH.get('music') if CH.get('music') in ('ceria', 'santai', 'tanpa') else 'ceria'
_P = CH.get('product') if isinstance(CH.get('product'), dict) else {}


def _t(v, n):
    return _eja(re.sub(r'[\r\n<>]+', ' ', str(v or '')).strip()[:n])


# Salah ketik yang sering muncul di isian produk. Dibetulkan di sini, karena Gemini suka menyalinnya apa adanya.
EJAAN = {'kranjang': 'keranjang', 'krenjang': 'keranjang', 'kerangjang': 'keranjang', 'kunjngi': 'kunjungi', 'skarang': 'sekarang', 'chekout': 'checkout', 'cekout': 'checkout', 'gratiss': 'gratis', 'diskaun': 'diskon'}


def _eja(x):
    def ganti(m):
        k = m.group(0); b = EJAAN.get(k.lower(), k); return b if b is k else b[0].upper() + b[1:] if k[0].isupper() else b
    x = re.sub(r'[A-Za-z]+', ganti, x); return re.sub(r'\bRp\.? ?(?=\d)', 'Rp', x, flags=re.I)


FOTO = [{'file': os.path.basename(str(q.get('file'))), 'potong': bool(q.get('potong'))} for q in (_P.get('photos') or [])[:3] if isinstance(q, dict) and q.get('file')]
LOGO = _P.get('logo') if isinstance(_P.get('logo'), dict) and _P['logo'].get('file') else None
LOGO = {'file': os.path.basename(str(LOGO['file'])), 'potong': bool(LOGO.get('potong'))} if LOGO else None
JASA = _P.get('kind') == 'jasa'
PRODUCT = {'photos': FOTO, 'logo': LOGO, 'kind': 'jasa' if JASA else 'barang', 'name': _t(_P.get('name'), 80), 'about': _t(_P.get('about'), 300),
           'benefits': [_t(b, 100) for b in (_P.get('benefits') or [])[:5] if _t(b, 100)],
           'audience': _t(_P.get('audience'), 120), 'price': _t(_P.get('price'), 40), 'cta': _t(_P.get('cta'), 80)}
AD_ANGLES = ['a relatable daily problem and the product as the fix', 'the single strongest benefit, shown in action',
             'who the product is for and when they will love it', 'a before-and-after feeling (no fake numbers)',
             'a surprising question that leads to the product', 'a quick "3 reasons" list from the given benefits']
if THEME == 'ad':
    CATS = AD_ANGLES
LANG = 'id' if str(CH.get('language') or 'en').lower() == 'id' else 'en'
if LANG == 'id':
    VOICE = str(CH.get('tts_voice') or 'Kore')
else:
    VOICE = str(CH.get('voice') or 'am_puck')
N = int(os.environ.get('VIDEOS') or CH.get('videos_per_day') or 2)
KEY = os.environ.get('GEMINI_API_KEY', '').strip()
TG = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
MOCK = os.environ.get('MOCK') == '1'
OUT = os.path.join(ROOT, 'out')
CONF_DIR = os.path.join(ROOT, 'configs')
DONE = os.path.join(ROOT, 'cartoon_done.txt')
TG_API = os.environ.get('TG_API', 'https://api.telegram.org')
SECRETS = [s for s in (KEY, TG, os.environ.get('CF_API_TOKEN', '').strip()) if s]


def scrub(t):
    t = str(t)
    for s in SECRETS:
        t = t.replace(s, '***')
    return t


def log(*a):
    print(scrub(' '.join(str(x) for x in a)), flush=True)


def err(e):
    r = getattr(e, 'response', None)
    if r is not None:
        return scrub(f'HTTP {r.status_code}: {r.text[:200]}')
    return scrub(f'{type(e).__name__}: {str(e)[:200]}')


PROMPT = """{INTRO}

{TOPICS}
Avoid these past titles: {AVOID}

Rules for every video:
{RULES}
- "say": casual, short sentences. No profanity, no real people, brands or copyrighted characters.
- "caption": 2-6 word caption shown on screen (different wording from the narration).
- "expression": one of happy, shock, panic, sleepy, angry, sad, smug, cry, love, confused.
- "action": what the host physically does (ACT it out, vary it every scene): one of idle, talk, sit, walk, run, jump, fall,
  facepalm, shrug, point, dance, sleep, shiver, type, celebrate. "sit" = sitting on an office chair (work, class, cafe, waiting): use it in 1-2 scenes.
- "other": second character in the scene or none: one of none, boss, friend, mom, cat. Use it in 2-3 scenes for conflict/reaction.
  "other_expression": their face (same list as expression).
- "fx": one of none, impact (big shock moment), speed, sparkle, rain (sad), idea, hearts, stars, fire (stress).
- "prop": one of none, alarm, phone, wallet, coffee, laptop, food, money, clock, bed.
  phone/coffee/wallet/money are held in the host's hand; laptop sits on a desk (pair with action "type"); food is a plate on a table;
  alarm stands on a nightstand; clock hangs on the wall; bed + action "sleep" = the host lies in bed under a blanket.
- "sign": OPTIONAL, 1-4 words printed on a paper the host holds up when a document tells the joke or fact (e.g. "BILL: $900", "8 HOURS"); only with prop none. Otherwise "".
- "setting": the place, exactly one of: living room, bedroom, kitchen, office, school, shop, park, street.
  Add " at night" when the scene happens at night, e.g. "bedroom at night". Use 2 to 4 different places per video and
  keep the same text for consecutive scenes in the same place.
- "title": under 60 chars, curiosity + relatable.
- "description": 1-2 sentences + a question for the comments.
- "hashtags": 6-8 hashtags including #shorts.

Return ONLY JSON: {"videos": [{"title": "...", "description": "...", "hashtags": "...",
"scenes": [{"setting": "...", "expression": "...", "action": "...", "other": "...", "other_expression": "...",
"fx": "...", "prop": "...", "sign": "", "caption": "...", "say": "..."}]}]}"""

_WHO = {'kucing': 'a cute cartoon cat', 'beruang': 'a cute cartoon bear', 'kelinci': 'a cute cartoon rabbit', 'polos': 'a cute original cartoon creature'}.get(
    CHARACTER.get('tokoh'), 'a cartoon woman' if CHARACTER.get('rambut') in ('hijab', 'panjang') else 'a cartoon person')
if CHARACTER.get('gambar'):
    _WHO = 'the original cartoon character of this channel (its kind and gender are unknown, so never mention them)'
_HOST = f'The ONLY recurring character is the host: {_WHO}. Never describe how the host looks. Global English audience.'
_LANG_ID = ('\nLANGUAGE (very important): the audience is Indonesian. Write "title", "description", "hashtags" (mix Indonesian tags with #shorts), '
            '"say", "caption" and "sign" in natural, casual everyday Indonesian (kamu/aku, short spoken sentences), NOT in English. Never mix an English word into "caption" or "sign": write "kerja keras", not "kerja hard". '
            'Write "say" so a text-to-speech voice reads it correctly: spell numbers and symbols as words ("62,5 persen", "dua puluh"), '
            'no abbreviations, no emoji. Keep "setting", "expression", "action", "fx", "prop" and every other code in English exactly as listed '
            '(they are codes, never shown or spoken).')
_LEN = ('- {SC_MIN} to {SC_MAX} scenes, total narration {WORDS_MIN} to {WORDS_MAX} words (about {DUR} seconds). '
        'The video MUST feel complete at that length: do not stop early and do not pad.')
THEME_PARTS = {
    'humor': {
        'intro': 'You write daily YouTube Shorts / Instagram Reels for "{BRAND}", a channel about: {NICHE}.\n' + _HOST +
                 '\nThe host can speak in first person ("me") when the moment is relatable, or talk to the viewer ("you") when he explains something.',
        'topics': 'Write {N} NEW videos. Video number k MUST be about the k-th category below (inside the niche), each a different topic.\nCategories: {CATS}',
        'rules': _LEN + """
- First scene = the hook: an instantly interesting or relatable moment.
- Last scene is a punchline or twist that makes people comment or share ("tag someone who...", or a question to the viewer).
- Every scene teaches or shows ONE concrete, accurate thing from the niche, told with humor. Facts must be correct; say "could" or "might" when unsure.""",
    },
    'edu': {
        'intro': 'You write daily educational YouTube Shorts / Instagram Reels for "{BRAND}", a channel about: {NICHE}.\n' + _HOST +
                 '\nThe host explains things to the viewer ("you") in a friendly, clear way.',
        'topics': 'Write {N} NEW videos. Video number k MUST be about the k-th category below (inside the niche), each a different topic.\nCategories: {CATS}',
        'rules': _LEN + """
- First scene = the hook: a surprising question or claim the viewer wants answered.
- Every scene gives ONE concrete, accurate fact or step in plain words. Only light humor. Facts must be correct; say "could" or "might" when unsure. No medical, legal or financial advice.
- Last scene = a one-line takeaway plus a question to the viewer.""",
    },
    'belajar': {
        'intro': 'You write daily mini-lessons (YouTube Shorts / Instagram Reels) for "{BRAND}", a channel that teaches: {NICHE}.\n' + _HOST +
                 '\nThe host is a patient, cheerful teacher talking to the learner ("you").\nLEARNER: {TINGKAT}',
        'topics': 'Write {N} NEW lessons. Lesson number k MUST teach ONE small thing from the k-th unit below, and must be understandable without seeing any other lesson.\nUnits: {CATS}',
        'rules': _LEN + """
- The learner must be able to DO or EXPLAIN one new thing after the video. Teach exactly one idea, not a list of facts.
- Order: (1) hook: a small problem or question the learner cannot answer yet; (2) the idea in one plain sentence; (3) one concrete everyday example worked out step by step;
  (4) one common mistake and how to avoid it; (5) a quick quiz question; (6) LAST scene: the quiz answer with the short reason.
- Everything must be correct. Solve every calculation, translation and the quiz yourself before writing. Only teach things that are in standard textbooks. If you are not sure, choose another topic.
- Use "sign" in 2 to 4 scenes for the key word, formula, example or quiz ("7 x 8 = 56"). In those scenes "prop" is "none" and the action is point, talk or idle. The narration must say what is on the sign.
- Explain every difficult word the first time it is used. No medical, legal or financial advice. Never make fun of the learner.
- "title": what the learner will be able to do, no clickbait.""",
    },
    'serial': {
        'intro': 'You write one ongoing animated adventure series (YouTube Shorts / Instagram Reels) called "{BRAND}". Its world and premise: {NICHE}.\nThe audience: {PENONTON}\n'
                 'Recurring characters: the host (' + _WHO + ') and the best friend. Never describe how they look. Global English audience.\nThis is fiction told as live dialogue, every episode continues the same story.',
        'topics': 'Write {N} NEW episode, the next one in the series.{CATS}',
        'rules': _LEN + """
- Every scene moves the plot forward with something the viewer can SEE. Use the settings, actions, props and fx to act it out.
- A real range of emotions, one funny moment, and one clever or kind choice by the characters. Magic and fantasy are welcome when they fit the world.
- Family-friendly: no violence, weapons, death, romance or cruelty. Danger is exciting but never gruesome. Every new name and place is original, never from existing films, series, games or books.""",
    },
    'ad': {
        'intro': 'You write short product ad videos (YouTube Shorts / Reels / TikTok) for the brand "{BRAND}".\n'
                 'PRODUCT FACTS (use ONLY these facts, never invent any, and write the video in English even if the facts are in another language):\n{PRODUCT}\n' + _HOST +
                 '\nThe host is the friendly presenter of the product.',
        'topics': 'Write {N} NEW ad videos for the SAME product. Video number k MUST use the k-th angle below, so every video feels different.\nAngles: {CATS}',
        'rules': _LEN + """
- Structure: hook in the first 3 seconds (a relatable problem or a surprising question) -> the problem -> product reveal (say the product name) -> 2 or 3 benefits taken from the product facts -> a clear call to action.
- The last scene narration ends with the call to action from the product facts (if none is given: "Check the link to learn more").
- NEVER invent reviews, testimonials, statistics, prices, discounts, awards, guarantees, or medical, health or income claims. No "best in the world" claims. No competitor names.
- Do not say "guaranteed" / "dijamin" or any similar promise. If a fact has an obvious spelling mistake, write it correctly.
- A price may appear in "sign" only if it is in the product facts. Keep it fun and honest; show the product through props, signs and reactions.
- "description": 1-2 sentences about the product + the call to action.""",
    },
    'story': {
        'intro': 'You write short animated stories (YouTube Shorts / Instagram Reels) for "{BRAND}", a channel about: {NICHE}.\n' + _HOST +
                 '\nThe host is the main character; other characters join through "other". Tell the story in first person or with a light narrator voice.',
        'topics': 'Write {N} NEW complete mini-stories. Story number k MUST grow from the k-th premise below, each a different story.\nPremises: {CATS}',
        'rules': _LEN + """
- Every story has a clear arc: setup (scene 1 is also the hook), a problem or conflict, an escalation, and a twist or payoff in the last scene.
- Every scene moves the plot forward. Use a real range of emotions and vary actions, "other" characters and settings.
- Family-friendly. End with something that makes people comment (a question, a cliffhanger, or a sweet payoff).""",
    },
}


EPISODE = None  # diisi main() untuk tema serial
PELAJAR = {'anak': 'primary school children, 7 to 12 years old. Very short sentences, familiar words, examples from play, food, family and school.',
           'remaja': 'teenagers in middle or high school, 13 to 18 years old. Clear and quick, examples from school and daily life.',
           'umum': 'adult beginners who are new to the subject. Practical examples from daily life and work.'}


def done_titles():
    if not os.path.exists(DONE):
        return []
    return [l.strip() for l in open(DONE, encoding='utf-8') if l.strip()][-200:]


def pick_models():
    r = requests.get('https://generativelanguage.googleapis.com/v1beta/models', headers={'x-goog-api-key': KEY}, timeout=30)
    r.raise_for_status()
    names = [m['name'] for m in r.json().get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', [])]
    bad = ('image', 'tts', 'audio', 'embedding', 'live', 'thinking', 'robotics', 'computer', 'gemma', 'learnlm', 'vision')
    good = [n for n in names if 'flash' in n and not any(b in n for b in bad)]

    def score(n):
        v = re.search(r'gemini-(\d+(?:\.\d+)?)', n)
        return (float(v.group(1)) if v else 0, 'lite' not in n, 'preview' not in n and 'exp' not in n)
    good.sort(key=score, reverse=True)
    return good[:8] or ['models/gemini-2.5-flash']


def valid(v):
    sc = v.get('scenes') if isinstance(v, dict) else None
    if not v.get('title') or not isinstance(sc, list) or not 3 <= len(sc) <= SC_MAX + 6:
        return False
    for s in sc:
        if not isinstance(s, dict) or not str(s.get('say', '')).strip():
            return False
        if str(s.get('expression', '')).lower() not in film.EXPRESSIONS:
            s['expression'] = 'happy'
        if str(s.get('prop', '')).lower() not in film.PROPS:
            s['prop'] = 'none'
        if str(s.get('action', '')).lower() not in film.ACTIONS:
            s['action'] = 'talk'
        s['sign'] = str(s.get('sign') or '').strip()[:40] if s.get('prop', 'none') == 'none' else ''
    return True


SATUAN = ['', 'satu', 'dua', 'tiga', 'empat', 'lima', 'enam', 'tujuh', 'delapan', 'sembilan', 'sepuluh', 'sebelas']


def terbilang(n):
    if n < 12:
        return SATUAN[n]
    for batas, nama, satu in ((20, None, None), (100, None, None), (200, None, None), (1000, 'ratus', None), (2000, None, None), (10 ** 6, 'ribu', 1000), (10 ** 9, 'juta', 10 ** 6), (10 ** 12, 'miliar', 10 ** 9)):
        if n < batas:
            x = (SATUAN[n - 10] + ' belas' if batas == 20 else SATUAN[n // 10] + ' puluh ' + terbilang(n % 10) if batas == 100 else 'seratus ' + terbilang(n - 100) if batas == 200 else
                 SATUAN[n // 100] + ' ratus ' + terbilang(n % 100) if batas == 1000 else 'seribu ' + terbilang(n - 1000) if batas == 2000 else terbilang(n // satu) + ' ' + nama + ' ' + terbilang(n % satu))
            return x.strip()
    return str(n)


def ucapkan_rupiah(x):
    """'Rp. 120.000' -> 'seratus dua puluh ribu rupiah', supaya dibaca benar dan subtitelnya tidak terpotong di titik."""
    def ganti(m):
        n = int(re.sub(r'\D', '', m.group(1))); d = m.group(2) or ''; kali = {'ribu': 1000, 'rb': 1000, 'k': 1000, 'juta': 10 ** 6, 'jt': 10 ** 6}.get((m.group(3) or '').lower(), 1); kali_n = n * kali + (int(d) * kali // 10 ** len(d) if d and kali > 1 else 0)
        return terbilang(kali_n) + ' rupiah' if 0 < kali_n < 10 ** 12 else m.group(0)
    x = re.sub(r'\bRp\.? ?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2})(?= ?(?:ribu|rb|k|juta|jt)\b)|,-|,00)?(?: ?(ribu|rb|k|juta|jt)\b)?', ganti, str(x), flags=re.I)
    return re.sub(r'\brupiah rupiah\b', 'rupiah', x)


_DI = re.compile(r'(?<!\w)(di|ke)(mana|sini|sana|situ|atas|bawah|dalam|luar)(?!\w)', re.I)  # "dimana" ditulis terpisah


def rapikan_ucapan(v):
    """Naskah bahasa Indonesia: harga dibaca sebagai kata, salah ketik dibetulkan, ajakan tidak berhuruf besar di tengah kalimat."""
    for s in v['scenes']:
        x = _DI.sub(r'\1 \2', _eja(str(s['say']))); c = PRODUCT['cta']
        if c and c[0].isupper() and not (len(c) > 1 and c[1].isupper()):
            x = re.sub(r'(?<=[a-z,] )' + re.escape(c.split()[0]) + r'\b', c.split()[0].lower(), x)
        s['say'] = ucapkan_rupiah(x)
        for k in ('caption', 'sign'):
            s[k] = _DI.sub(r'\1 \2', _eja(str(s.get(k) or '')))
    for k in ('title', 'description'):
        v[k] = _DI.sub(r'\1 \2', _eja(str(v.get(k) or '')))
    return v


def product_text():
    p = PRODUCT
    lines = [f"- Name: {p['name'] or 'the product'}"]
    if JASA:
        lines.append('- Type: a SERVICE business. Nothing is shipped or put in a cart; the customer contacts or books the business.')
    if p['about']:
        lines.append(f"- What it is: {p['about']}")
    if p['benefits']:
        lines.append('- Benefits: ' + '; '.join(p['benefits']))
    if p['audience']:
        lines.append(f"- For: {p['audience']}")
    if p['price']:
        lines.append(f"- Price: {p['price']}")
    if p['cta']:
        lines.append(f"- Call to action: {p['cta']}")
    return '\n'.join(lines)


def build_prompt(n, cats, avoid):
    part = THEME_PARTS[THEME]
    pr = PROMPT.replace('{INTRO}', part['intro']).replace('{TOPICS}', part['topics']).replace('{RULES}', part['rules'])
    pr = pr.replace('{PRODUCT}', product_text() if THEME == 'ad' else '')
    if THEME == 'ad' and JASA:
        pr = pr.replace('You write short product ad videos', 'You write short ad videos for a service business').replace('ad videos for the SAME product', 'ad videos for the SAME service').replace(
            'product reveal (say the product name)', 'service reveal (say the service name and what it does)').replace('The host is the friendly presenter of the product.', 'The host is the friendly presenter of the service.')
        pr += '\nSERVICE AD: show the customer problem first, then how the service helps. Say "service", never "product". Do not invent working hours, areas, response times, certificates or years of experience.'
    if THEME == 'ad' and (FOTO or LOGO):  # foto asli produk atau logo usaha berdiri di samping tokoh
        pr = pr.replace('one of none, boss, friend, mom, cat.', 'one of none, boss, friend, mom, cat, product.') + (
            '\nPRODUCT PHOTO: "other": "product" shows ' + ('the REAL business logo' + (' and real photos of the work' if FOTO else '') if JASA or not FOTO else 'the REAL product photo') + ' standing next to the host. Use it in the reveal scene and in every scene after it, '
            'including the last scene. In those scenes use "prop": "none", "sign": "" and an action such as point, talk, celebrate, dance, jump or shrug. '
            'Never use it before the reveal.')
    if THEME == 'serial':
        pr = pr.replace('{PENONTON}', PELAJAR[TINGKAT].split('.')[0].replace('adult beginners who are new to the subject', 'teenagers and adults') + '.').replace('{CATS}', '').replace('- "title": under 60 chars, curiosity + relatable.\n', '')
        pr += serial.perintah(CH, EPISODE or serial.rencana(CH))
    if THEME in ('story', 'serial'):
        pr = pr.replace('office, school, shop, park, street.', 'office, school, shop, park, street, forest, castle, village, beach, cave.')
    if THEME == 'story':
        pr += dongeng.aturan_cerita(ANAK, pemeran.aktif(CH)) if dongeng.aktif(CH) else '\n- All characters, names and plots are original, never from existing films, series, games or books.'
        if ANAK:
            pr = pr.replace('End with something that makes people comment (a question, a cliffhanger, or a sweet payoff).', 'End with a sweet payoff.')
        if CH.get('level') in ('anak', 'remaja'):
            pr += '\nAUDIENCE: ' + PELAJAR[TINGKAT].split('.')[0] + '. Choose words, humour and conflicts that fit them.'
    if THEME == 'story' and pemeran.aktif(CH):
        pr += pemeran.perintah(CH, dongeng.aktif(CH))
    if ANAK or THEME in ('belajar', 'serial'):
        pr = pr.replace('{TINGKAT}', PELAJAR[TINGKAT]).replace('"title": under 60 chars, curiosity + relatable.', '"title": under 60 chars.')
        if ANAK:  # video khusus anak di YouTube tidak punya kolom komentar
            pr = pr.replace('"description": 1-2 sentences + a question for the comments.', '"description": 1-2 sentences about ' + ('this story' if THEME != 'belajar' else 'what the child learns') + '. Never ask children to comment, subscribe, follow or buy.')
    if pemeran.aktif(CH):  # contoh jawabannya ikut memuat pemeran, supaya Gemini tidak melewatkannya
        pr = pr.replace('"hashtags": "...",\n"scenes": [{"setting"', '"hashtags": "...", "cast": [{"name": "...", "figure": "..."}],\n"scenes": [{"star": "...", "speaker": "...", "setting"')
        pr = re.sub(r'- "other": second character.*?reaction\.\n', '- "other": the second character in the scene, see CAST RULES below.\n', pr, flags=re.S)
    if LANG == 'id':
        pr = (pr.replace('Global English audience.', 'Indonesian audience.')
                .replace('write the video in English even if the facts are in another language', 'write the video in Indonesian even if the facts are in another language')
                .replace('"Check the link to learn more"', '"Cek tautannya untuk info lengkap"')
                .replace('("tag someone who...", or a question to the viewer)', '("tag temanmu yang...", or a question to the viewer)')
              + _LANG_ID)
    for k, v in (('{SC_MIN}', SC_MIN), ('{SC_MAX}', SC_MAX), ('{WORDS_MIN}', WORDS_MIN), ('{WORDS_MAX}', WORDS_MAX), ('{DUR}', DURATION)):
        pr = pr.replace(k, str(v))
    if CH.get('layar') == 'horizontal':
        pr = (pr.replace('YouTube Shorts / Instagram Reels', 'YouTube videos').replace('YouTube Shorts / Reels / TikTok', 'YouTube').replace('6-8 hashtags including #shorts', '6-8 hashtags, never #shorts')
              .replace('mix Indonesian tags with #shorts', 'Indonesian tags, never #shorts'))
    return (pr.replace('{BRAND}', BRAND).replace('{NICHE}', NICHE).replace('{N}', str(n))
            .replace('{CATS}', '; '.join(f'{i + 1}) {c}' for i, c in enumerate(cats)))
            .replace('{AVOID}', '; '.join(avoid[-60:]) or 'none'))


# Janji yang tidak ada di data produk tidak boleh lolos ke iklan, walaupun Gemini melanggar aturannya.
JANJI = re.compile(r'\b(garansi|bergaransi|jaminan|diskon|promo|gratis|cashback|terlaris|terbaik|nomor satu|no\.? ?1|testimoni|discount|warranty|guarantee|best ?sell\w*|money back|free (?:shipping|gift|delivery)|\d+ ?(?:%|persen|percent) off)\b', re.I)


def _halus(x):
    x = re.sub(r'\s*\b(di ?jamin|guaranteed(?: to)?)\b[ ,]*', ' ', str(x or ''), flags=re.I).strip(); x = re.sub(r'\s+([,.!?])', r'\1', x)
    return x[:1].upper() + x[1:]


def jujur(v, paksa=False):
    """Iklan: buang kata "dijamin", tolak janji karangan. paksa: adegannya dibuang, bukan videonya. Hasil: True kalau boleh dipakai."""
    fakta = product_text().lower(); melanggar = lambda x: any(m.group(0).lower() not in fakta for m in JANJI.finditer(str(x or '')))
    if not re.search(r'di ?jamin|guaranteed', fakta):
        for o, ks in [(v, ('title', 'description'))] + [(s, ('say', 'caption', 'sign')) for s in v['scenes']]:
            for k in ks:
                if re.search(r'di ?jamin|guaranteed', str(o.get(k) or ''), re.I):
                    o[k] = _halus(o[k])
    buruk = [s for s in v['scenes'] if any(melanggar(s.get(k)) for k in ('say', 'caption', 'sign'))]
    if not buruk and not melanggar(v['title']) and not melanggar(v.get('description')):
        return True
    if not paksa or len(v['scenes']) - len(buruk) < 3:
        return False
    v['scenes'] = [s for s in v['scenes'] if s not in buruk]
    if melanggar(v['title']):
        v['title'] = PRODUCT['name']
    if melanggar(v.get('description')):
        v['description'] = ' '.join(x for x in (PRODUCT['name'] + '.', PRODUCT['cta']) if x)
    return True


def ask_gemini(n, avoid):
    cats = random.sample(CATS, min(n, len(CATS)))
    if THEME == 'belajar':  # materinya berurutan, dari dasar ke lanjut
        mulai = sum(1 for l in open(DONE, encoding='utf-8') if l.strip()) if os.path.exists(DONE) else 0
        cats = [CATS[(mulai + i) % len(CATS)] for i in range(n)]
    if THEME == 'story' and dongeng.aktif(CH):  # dongeng berikutnya dalam daftar, dihitung dari jumlah video yang sudah jadi
        mulai = sum(1 for l in open(DONE, encoding='utf-8') if l.strip()) if os.path.exists(DONE) else 0
        cats = [dongeng.sebut(dongeng.ke(CH, mulai + i), LANG) for i in range(n)]
    while len(cats) < n:
        cats.append(random.choice(CATS))
    prompt = build_prompt(n, cats, avoid)
    last, tolak = None, 0
    models = pick_models()
    log('Gemini models to try:', models[:4])
    for putaran, model in [(p, m) for p in range(3) for m in models[:6]]:  # server sibuk: pindah model dulu, baru ulangi dari awal
        for attempt in range(2):
            try:
                r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/{model}:generateContent',
                                  headers={'x-goog-api-key': KEY}, timeout=90,
                                  json={'contents': [{'parts': [{'text': prompt}]}],
                                        'generationConfig': {'temperature': 1.0, 'responseMimeType': 'application/json'}})
                r.raise_for_status()
                txt = r.json()['candidates'][0]['content']['parts'][0]['text']
                vids = [v for v in json.loads(re.search(r'\{.*\}', txt, re.S).group(0)).get('videos', []) if valid(v)]
                if THEME == 'ad' and vids:
                    jadi = [v for v in vids if jujur(v, tolak >= 2)]
                    if not jadi:
                        tolak += 1; last = 'ad script contains claims that are not in the product facts'; log(f'{model}: naskah ditolak, ada janji yang tidak ada di data produk'); continue
                    vids = jadi
                if pemeran.aktif(CH) and vids:  # tokoh yang diceritakan harus tampil
                    bagian = [pemeran.pasang(v, THEME == 'serial', THEME == 'serial' and dongeng.aktif(CH)) for v in vids]; kurang = .5 if THEME == 'serial' else .6
                    if dongeng.aktif(CH) and min(bagian) < kurang and tolak < 2:
                        tolak += 1; last = 'the cast is missing from most scenes'; log(f'{model}: naskah ditolak, tokoh dongengnya kurang tampil ({min(bagian):.0%} adegan)'); continue
                if vids and LANG == 'id':
                    vids = [rapikan_ucapan(v) for v in vids]
                if vids:
                    log(f'{model}: {len(vids)} videos')
                    return vids[:n]
                last = 'no valid videos in answer'
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:  # salah tulis di kode sendiri tidak diulang-ulang
                last = err(e)
                log(f'{model} attempt {attempt + 1}:', re.sub(r'\s+', ' ', last)[:160])
                if isinstance(e, requests.RequestException):
                    break
                time.sleep(5)
        if model == models[:6][-1] and putaran < 2:
            time.sleep(60 * (putaran + 1))
    if 'HTTP 503' in str(last) or 'Timeout' in str(last):
        raise RuntimeError('Server Gemini sedang penuh. Coba lagi nanti lewat tab Actions.')
    raise RuntimeError(f'Gemini failed: {last}')


def chat_id():
    cid = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    f = os.path.join(ROOT, 'telegram_chat_id.txt')
    if not cid and os.path.exists(f):
        cid = open(f).read().strip()
    return cid


def tg_text(cid, text):
    if hasil.aktif(CH):
        return hasil.catat(scrub(text))
    if TG and cid:
        try:
            requests.post(f'{TG_API}/bot{TG}/sendMessage', timeout=30,
                          data={'chat_id': cid, 'text': scrub(text)[:4000], 'disable_web_page_preview': 'true'})
        except requests.RequestException as e:
            log('telegram gagal:', type(e).__name__)


def tg_video(cid, path, caption, v=None, yt=''):
    if hasil.aktif(CH) and v:
        return hasil.simpan(path, scrub(v['title']), scrub(f"{v.get('description', '')}\n\n{v.get('hashtags', '')}"), scrub(yt), log=log)
    if not (TG and cid):
        return
    try:
        with open(path, 'rb') as f:
            requests.post(f'{TG_API}/bot{TG}/sendVideo', timeout=300,
                          data={'chat_id': cid, 'caption': scrub(caption)[:1000], 'supports_streaming': 'true'},
                          files={'video': f}).raise_for_status()
    except Exception as e:
        log('telegram video failed:', err(e))
        tg_text(cid, caption)


def yt_status(path, v, i):
    """Unggah ke YouTube kalau tiga secret YT_* terisi. Hasilnya satu baris status untuk keterangan Telegram ('' bila nonaktif)."""
    if MOCK:
        return ''
    import yt_upload
    return scrub(yt_upload.status_line(path, v, i, BRAND, CH, LANG, log))


def fake_tts(txt, voice, speed):
    """Suara tiruan untuk uji MOCK (bukan suara asli)."""
    import numpy as np
    n = int(24000 * max(0.8, len(txt) * 0.065 / speed))
    t = np.arange(n) / 24000
    return (0.2 * np.sin(2 * np.pi * 140 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def pick_tts():
    """None = suara Kokoro bawaan mesin (Inggris). Bahasa Indonesia = suara Gemini TTS dengan kunci pengguna."""
    if LANG != 'id':
        return None
    import tts_gemini
    return tts_gemini.make_tts(KEY, str(CH.get('tts_model') or os.environ.get('GEMINI_TTS_MODEL') or ''), log=log)


def suara_kedua():
    """Suara sahabatnya: jelas beda dengan suara tokoh utama."""
    if LANG == 'id':
        return 'Puck' if VOICE in ('Kore', 'Zephyr', 'Aoede', 'Sulafat', 'Vindemiatrix') else 'Kore'
    return 'am_puck' if VOICE[1:2] == 'f' else 'af_bella'


def main():
    global EPISODE
    cid = chat_id()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(CONF_DIR, exist_ok=True)
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)).strftime('%Y-%m-%d')
    if MOCK:
        vids = [json.load(open(os.path.join(ROOT, 'mesin2d', 'contoh.json'), encoding='utf-8'))]
    else:
        if THEME == 'serial':
            EPISODE = serial.rencana(CH)
            vids = ask_gemini(1, done_titles()) + [None] * (N - 1)
        else:
            vids = ask_gemini(N, done_titles())
    tts_real = None if MOCK else pick_tts()
    if THEME == 'serial' and MOCK:
        EPISODE = serial.rencana(CH)
    for i, v in enumerate(vids, 1):
        if THEME == 'serial':
            if i > 1:  # tiap episode ditulis sesudah yang sebelumnya selesai, supaya ceritanya nyambung
                EPISODE = serial.rencana(CH); v = ask_gemini(1, done_titles())[0]
            v = serial.rapikan(v, EPISODE, LANG); v['voice2'] = suara_kedua()
        if CH.get('layar') == 'horizontal':
            v.update({k: re.sub(r'(?i)\s*#shorts?\b', '', str(v.get(k) or '')).strip() for k in ('title', 'hashtags')})
        if v.get('cast'):
            v['voices'] = pemeran.suara(v['cast'], LANG, (VOICE, v.get('voice2')))
        v.update(voice=VOICE, brand=f'{BRAND}  Eps {EPISODE["no"]}' if THEME == 'serial' else BRAND, character=CHARACTER, mood=MOOD, product=PRODUCT if THEME == 'ad' else None)
        for s in v['scenes']:
            s['huruf_asli'] = THEME == 'belajar'
        log(f'--- Video {i}/{len(vids)}: {v["title"]}')
        path = engine.build(v, OUT, log=log, tts=fake_tts if MOCK else (tts_real or None))
        yt = yt_status(path, v, i)
        cap = f"🎬 {BRAND} {i}/{len(vids)}\n" + (yt + "\n" if yt else "") + f"\n{v['title']}\n\n{v.get('description', '')}\n{v.get('hashtags', '')}"
        tg_video(cid, path, cap, v, yt)
        if not MOCK:
            clean = {k: val for k, val in v.items() if not k.startswith('_') and k not in ('character', 'brand', 'mood', 'product', 'voice2', 'voices')}
            clean['scenes'] = [{k: val for k, val in s.items() if not k.startswith('_')} for s in v['scenes']]
            json.dump(clean, open(os.path.join(CONF_DIR, f'{today}_c{i}.json'), 'w'), indent=1, ensure_ascii=False)
            with open(DONE, 'a', encoding='utf-8') as f:
                f.write(v['title'].strip() + '\n')
        if THEME == 'serial':
            serial.catat(v, EPISODE)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        log('FAILED:', err(e))
        tg_text(chat_id(), f'❌ {BRAND} gagal: {err(e)}' if not hasil.aktif(CH) else hasil.jelas(err(e)))
        raise
