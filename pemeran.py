"""Pemeran: tokoh cerita selain tokoh utama (semut, raksasa, putri, dan seterusnya) untuk tema Cerita dan Serial.

Bentuknya ada di mesin2d/pemeran.json. Gemini memilih dari daftar itu, lalu berkas ini memastikan tokoh yang diceritakan memang tampil di layar.
"""
import json
import os
import re

DAFTAR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mesin2d', 'pemeran.json'), encoding='utf-8'))
MAKS = 4
SUARA = {'id': {'m': ('Charon', 'Puck', 'Fenrir', 'Algieba'), 'f': ('Aoede', 'Sulafat', 'Zephyr', 'Vindemiatrix', 'Kore')},
         'en': {'m': ('am_michael', 'am_fenrir', 'bm_george', 'am_puck'), 'f': ('af_bella', 'bf_emma', 'af_heart')}}


# Benda dan efek harus sama dengan yang diceritakan. Benda latar boleh tampil bersama papan tulisan.
LATAR = ('book', 'flowers', 'bush')
SEBUT = {'book': r'buku(?:nya|ku|mu)?|kitab|books?', 'bush': r'semak(?:-semak)?|belukar|bush(?:es)?', 'flowers': r'bunga(?:-bunga)?|kembang|flowers?|blossoms?',
         'laptop': r'laptop|komputer|computer', 'phone': r'hp|ponsel|telepon|handphone|phones?'}
NYATA = {'rain': r'hujan\w*|kehujanan|gerimis|badai|basah\w*|rain\w*|storm\w*|drizzl\w*', 'fire': r'api|apinya|(?:ter|mem|ke)?bakar\w*|kebakaran|obor|kobaran|berkobar|menyala-nyala|unggun|fires?|burn\w*|flames?|torch\w*|campfire'}
AJAIB = r'ajaib|sihir|magis|bersinar|bercahaya|menyala|magic\w*|glow\w*|shin(?:es?|ing)'


GERAK = ('walk', 'run', 'jump', 'fall', 'dance', 'sleep', 'shiver', 'celebrate')
KAMI = r'aku|saya|kami|kita|mereka|kamu|\w+ku|i|we|us|they|you|my'


# Berubah wujud di tengah cerita: putri menjadi keong emas, lalu kembali menjadi putri
NAMA = {'snail': r'(?:keong|siput)(?: (?:mas|emas|ajaib))?|(?:golden )?snail', 'monkey': r'(?:lutung|kera|monyet)(?: hitam)?|monkey', 'frog': r'katak|kodok|frog', 'bird': r'burung|bird', 'fish': r'ikan(?: mas| emas)?|(?:gold)?fish',
        'dragon': r'naga|dragon', 'goose': r'angsa|swan|goose', 'mouse': r'tikus|mouse', 'cat': r'kucing|cat', 'dog': r'anjing|dog', 'donkey': r'keledai|donkey', 'prince': r'pangeran|prince', 'princess': r'(?:putri|puteri)(?: cantik)?|(?:beautiful )?princess',
        'giant': r'raksasa|giant', 'old_woman': r'nenek(?: tua)?|old woman', 'puppet': r'boneka kayu|puppet'}
UBAH = r'(?:berubah|menjelma|diubah|mengubah\w*|menyihir\w*|disihir|dikutuk|mengutuk\w*|kembali|turn\w*|transform\w*|chang\w*|becom\w*|became)'
BELUM = r'akan|tolong|ubahlah|bagaimana|ingin|mau|bisa|bisakah|kalau|jika|agar|supaya|harus|hampir|will|would|please|how|if|want\w*|can|could|must|should|to be'


def berubah(v):
    """Isi adegan yang menceritakan perubahan wujud, lalu pakai wujud barunya di adegan sesudahnya sampai ia kembali."""
    cast = v.get('cast') or []; asal = {c['figure']: c for c in cast}; kini = {}  # kini: wujud asal -> wujud sekarang
    for s in v['scenes']:
        say, wujud = str(s['say']), None
        m = re.search(UBAH + r'\W+(?:\w+\W+){0,5}?(?:menjadi|jadi|into|in to|back into|a|an)\s+(?:se(?:ekor|orang|buah)\s+|an?\s+)?(?P<w>' + '|'.join(f'(?P<{k}>{p})' for k, p in NAMA.items()) + r')(?!\w)', say, re.I)
        for k in ('star', 'other'):  # yang sudah berubah tetap tampil dengan wujud barunya
            s[k] = kini.get(s[k], s[k])
        if s['star'] == s['other']:
            s['other'] = 'none'
        if not m or _ada(BELUM, say[:m.start('w')]):
            continue
        jadi = next(k for k in NAMA if m.group(k)); lama = next((a for a, b in kini.items() if b in (s['star'], s['other'])), None)
        if lama and jadi == lama:  # kembali ke wujud semula
            dari, balik = kini.pop(lama), True
        else:
            bicara = s['star'] if s['speaker'] == 'star' else s['other'] if s['speaker'] == 'other' else None
            calon = [k for k in (s['star'], s['other']) if k in asal and k not in (jadi, 'witch') and k != bicara] or [k for k in (s['star'], s['other']) if k in asal and k != jadi and k == bicara and _ada(r'aku|saya|i', say)]
            if len(calon) > 1:
                calon = [k for k in calon if _ada(re.escape(asal[k]['kunci']) + '|' + NAMA.get(k, re.escape(DAFTAR[k]['nama'])), say[:m.start('w')])] or calon
            if len(calon) != 1 or jadi in (s['star'], s['other']):
                continue
            dari, balik = calon[0], False; kini[dari] = jadi
            if jadi not in asal:
                n = m.group('w').title(); asal[jadi] = {'name': n, 'figure': jadi, 'kunci': _kunci(n)}; cast.append(asal[jadi])
            asal[jadi]['suara_dari'] = dari
        s['wujud'] = {'siapa': 'star' if s['star'] == dari else 'other', 'jadi': jadi, 'kata': m.group('w').split()[0]}
        if s['star'] == dari and str(s.get('action')).lower() in ('fall', 'sleep', 'walk', 'run'):
            s['action'] = 'shiver'


def _ada(pola, teks):
    return bool(re.search(r'(?<!\w)(?:' + pola + r')(?!\w)', str(teks or ''), re.I))


def cocokkan(s, ajaib=False):
    """Benda yang disebut wajib terlihat, sedangkan api, hujan, laptop, dan HP hanya ada kalau memang diceritakan."""
    say, p = s.get('say'), str(s.get('prop') or 'none').lower().strip()
    fx = str(s.get('fx') or 'none').lower().strip()
    if fx in NYATA and not _ada(NYATA[fx], say):
        s['fx'] = 'none'
    if p in ('laptop', 'phone') and not _ada(SEBUT[p], say):
        p = 'none'
    if p in ('none', 'laptop', 'phone') and str(s.get('action')).lower() != 'sleep':
        p = next((k for k in LATAR if _ada(SEBUT[k], say)), p)
    if str(s.get('action')).lower() == 'type' and p != 'laptop':
        s['action'] = 'talk'
    s['prop'] = p
    if p == 'book':
        s['ajaib'] = ajaib or _ada(AJAIB, str(say) + ' ' + str(s.get('caption') or ''))


def aktif(ch):
    """Mode Google Flow tidak memakai pemeran, karena gambarnya dibuat pembeli."""
    return ch.get('theme') in ('story', 'serial') and ch.get('render') != 'flow'


def perintah(ch, dongeng, lama=()):
    serial = ch.get('theme') == 'serial'; figur = ', '.join(k if k == v['en'] else f"{k} ({v['en']})" for k, v in DAFTAR.items())
    tetap = 'the host or the best friend' if serial else 'the host'
    return ('\n\nCAST RULES (very important: the viewer must SEE everyone the story talks about; these WIN over the rules for "other" above):'
            f'\n- Add a top-level "cast" to the video: {"1 to" if dongeng else "0 to"} {MAKS} characters that are not {tetap}. Each has "name" (the name used in "say") and "figure" (the drawing that fits best). '
            f'"figure" is exactly one of: {figur}. Every character needs a different figure. If a traditional character is missing in this list, choose the closest one.'
            + (f'\n- Characters from the previous part keep their name and figure: {"; ".join(f"{a} = {b}" for a, b in lama)}.' if lama else '')
            + '\n- Add "star" to every scene: who stands in the main place and performs "action" with "expression": "host" or a cast name.'
            f'\n- "other" is the second character in the scene: none{", friend" if serial else ""} or a cast name. Never use boss, mom or cat.'
            f'\n- "speaker" is WHO says the words in "say" out loud, by name: "narrator" (the host tells what happens), "host"{", "+chr(34)+"friend"+chr(34) if serial else ""} or a cast name. Never write "star" or "other" here. '
            'Check every line: the one who is spoken TO or spoken ABOUT is never the speaker. "Wow, you can talk!" said to a monkey is spoken by the host'
            + (' or the friend' if serial else '') + ', not by the monkey. The speaker must be visible in that scene as the "star" or the "other".'
            + ('\n- When the narrator talks about the host and the friend, he is one of them: say "we" ("kami" in Indonesian), never "they".' if serial else '')
            + '\n- Read every line once more as a native speaker: pronouns must fit the speaker (a princess says "my palace", not "her palace").'
            '\n- When "say" mentions a cast character, or that character does something, it MUST be the "star" or the "other" of that same scene. Never talk about somebody who is not visible.'
            '\n- "action" and "expression" belong to the star: if the grasshopper dances, the grasshopper is the star.'
            '\n- The picture must match the words exactly. "fx": "rain" only when it really rains in "say", "fire" only when something really burns; never use them for a feeling. '
            '"prop" has three more choices: book (the open book the line talks about), flowers (a flower bed growing out of the ground), bush (a bush that rustles). '
            'Use a prop only when "say" names that object, and prefer lines about things that can be shown with these settings, actions, props and figures.'
            + ('\n- The host is the storyteller: the star of the first and the last scene only. In ALL other scenes the star is a cast character, and at least 3 scenes show two cast characters together talking to each other.' if dongeng and not serial else
               '\n- At least two thirds of the scenes show a cast character. In 3 to 5 scenes two cast characters, or one alone, act without the two friends; the others show a friend together with a cast character.' if dongeng else
               '\n- Use the cast whenever the story needs somebody else, and let them speak.'))


def _kunci(nama):
    return re.sub(r'^(si|sang|the)\s+', '', re.sub(r'\s+', ' ', str(nama or '')).strip().lower())


def rapikan(v):
    """Cast yang sah: [{name, figure, kunci}]. Nama dan gambar yang kembar dibuang."""
    out = []
    for c in v.get('cast') if isinstance(v.get('cast'), list) else []:
        if not isinstance(c, dict):
            continue
        f, n = str(c.get('figure') or '').strip().lower().replace(' ', '_').replace('-', '_'), re.sub(r'[<>\r\n]+', ' ', str(c.get('name') or '')).strip()[:30]
        if f in DAFTAR and len(_kunci(n)) > 1 and f not in [o['figure'] for o in out] and _kunci(n) not in [o['kunci'] for o in out]:
            out.append({'name': n, 'figure': f, 'kunci': _kunci(n)})
    return out[:MAKS]


def pasang(v, serial=False, ajaib=False):
    """Isi star, other, dan speaker tiap adegan menjadi kode yang pasti, lalu tampilkan tokoh yang disebut tapi belum terlihat.

    Hasil: bagian adegan (0 sampai 1) yang menampilkan pemeran."""
    cast = rapikan(v); v['cast'] = cast; nama = {}
    for c in cast:
        nama[c['kunci']] = nama[c['figure']] = c['figure']
    ada = [c['figure'] for c in cast]; pola = [(c['figure'], re.compile(r'(?<!\w)' + re.escape(c['kunci']) + r'(?!\w)', re.I)) for c in cast]

    def kode(x, lain):
        x = _kunci(x); return nama.get(x) or (x if x in lain else None)
    tampil = 0
    for s in v['scenes']:
        star = kode(s.get('star'), ('host',)) or 'host'
        other = kode(s.get('other'), ('none', 'friend', 'boss', 'mom', 'cat') if not cast else ('none', 'friend') if serial else ('none',)) or 'none'
        if other == star:
            other = 'none'
        sp = _kunci(s.get('speaker')); siapa = nama.get(sp) or ('friend' if sp == 'friend' and serial and cast else None)
        disebut = [f for f, p in pola if p.search(str(s['say']))]
        if siapa and siapa not in (star, other):  # pembicara yang belum terlihat masuk ke adegan
            if other == 'none' or siapa != 'friend' and other not in disebut:
                other = siapa; s['other_expression'] = s.get('expression')
            elif siapa == 'friend':  # sahabat selalu di kanan, jadi lawan bicaranya pindah ke tempat utama
                if star == 'host' or star not in disebut:
                    star = other; s['expression'], s['other_expression'] = s.get('other_expression'), s.get('expression')
                other = 'friend'
            else:
                star = siapa
        elif sp == 'host' and serial and star != 'host' and cast and (other in ('none', 'friend') or other not in disebut):  # tokoh utama berbicara, jadi ia harus terlihat
            star, other = 'host', star; s['expression'], s['other_expression'] = s.get('other_expression') if s.get('other_expression') in ('happy', 'sad', 'shock', 'panic', 'confused') else 'happy', s.get('expression')
        sp = 'other' if siapa and siapa == other else 'star' if siapa and siapa == star else 'other' if sp in ('other', 'friend') else 'star' if sp == 'star' else 'narrator'
        tidur = str(s.get('action')).lower() == 'sleep'
        for f in disebut:
            if f in (star, other):
                continue
            if other == 'none' and not tidur:
                other = f
            elif star == 'host' and sp == 'other':  # yang berbicara tetap di tempatnya, tokoh yang diceritakan mengisi tempat utama
                star = f
            elif other == 'friend':
                other = f
            elif star == 'host' and ada:  # tokoh utama menjadi pencerita di luar layar
                star, sp = f, 'narrator'
        if sp == 'other' and other == 'none':
            sp = 'narrator'
        if sp == 'star' and star == 'host':
            sp = 'narrator'  # tokoh utama di layar: suaranya sama dengan pencerita
        # "Seorang putri datang": yang diceritakan bergerak adalah putrinya, jadi ia yang mengisi tempat utama
        if sp == 'narrator' and star == 'host' and other in ada and str(s.get('action')).lower() in GERAK and not _ada(KAMI, s['say']) and (
                other in disebut or _ada(re.escape(DAFTAR[other]['nama'].split()[0]) + '|' + re.escape(DAFTAR[other]['en'].split()[-1]), s['say'])):
            star, other = other, 'friend' if serial else 'none'; s['expression'], s['other_expression'] = s.get('other_expression'), s.get('expression')
        s['star'], s['other'], s['speaker'] = star, other, sp
        cocokkan(s, ajaib); tampil += star in ada or other in ada
    if cast:
        berubah(v)
    return tampil / max(1, len(v['scenes']))


def suara(cast, bahasa, dipakai):
    """Suara tiap pemeran: cocok dengan tokohnya dan sebisa mungkin berbeda satu sama lain."""
    out, habis = {}, set(dipakai)
    for c in cast:
        pilih = SUARA['id' if bahasa == 'id' else 'en'][DAFTAR[c['figure']]['suara']]
        out[c['figure']] = next((s for s in pilih if s not in habis), pilih[len(out) % len(pilih)]); habis.add(out[c['figure']])
    for c in cast:  # wujud baru memakai suara orang yang sama
        if c.get('suara_dari') in out:
            out[c['figure']] = out[c['suara_dari']]
    return out
