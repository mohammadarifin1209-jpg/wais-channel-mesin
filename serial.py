"""Tema Serial: kisah bersambung dengan tokoh tetap. Ingatan ceritanya ada di serial.json, ditulis sesudah videonya jadi.

channel.json: "theme": "serial", "niche" (dunia ceritanya), "categories" (garis besar musim pertama, berurutan), "tokoh", "sahabat".
"""
import json
import os
import re

import dongeng
import pemeran

ROOT = os.path.dirname(os.path.abspath(__file__))
BERKAS = os.environ.get('SERIAL_FILE') or os.path.join(ROOT, 'serial.json')
SIMPAN = 60  # episode yang diingat
TAMAT = {'id': 'Bersambung', 'en': 'To be continued'}


def baca():
    try:
        d = json.load(open(BERKAS, encoding='utf-8'))
        return [e for e in d.get('episode') or [] if isinstance(e, dict) and isinstance(e.get('no'), int)]
    except (OSError, ValueError, AttributeError):
        return []


def rencana(ch):
    """Nomor episode berikutnya dan tugasnya dalam musim itu."""
    garis = [str(c) for c in ch.get('categories') or [] if str(c).strip()]
    dari_dongeng = dongeng.aktif(ch)
    garis = garis if len(garis) >= 6 and not dari_dongeng else []
    n, lalu = dongeng.BAGIAN if dari_dongeng else len(garis) or 12, baca()
    no = (lalu[-1]['no'] if lalu else 0) + 1
    musim, ke = (no - 1) // n + 1, (no - 1) % n + 1
    cast = [c for c in (lalu[-1].get('cast') or []) if isinstance(c, list) and len(c) == 2] if lalu and ke > 1 else []
    return {'cast': cast, 'no': no, 'musim': musim, 'ke': ke, 'dari': n, 'akhir': ke == n, 'dongeng': dongeng.ke(ch, musim - 1) if dari_dongeng else None, 'garis': garis[ke - 1] if musim == 1 and garis else '', 'semua': garis if musim == 1 else []}


def perintah(ch, r):
    """Bagian perintah ke Gemini: tokoh, ingatan cerita, dan tugas episode ini."""
    a, b = str(ch.get('tokoh') or 'the host').strip(), str(ch.get('sahabat') or 'the best friend').strip()
    lalu = baca()
    ingat = '\n'.join(f"Episode {e['no']}: {e.get('ringkas', '')}" for e in lalu[-12:]) or '(nothing yet, this is the very first episode)'
    gantung = lalu[-1].get('gantung', '') if lalu else ''
    main = pemeran.aktif(ch)
    tugas = (f'Plan for this episode: {r["garis"]}' if r['garis'] else
             f'There is no written plan for this episode. Invent the next step of the same adventure. Season {r["musim"]} '
             + ('starts now: a fresh goal and a new place in the same world.' if r['ke'] == 1 else f'is at part {r["ke"]} of {r["dari"]}.'))
    if r.get('dongeng'):
        tugas = dongeng.tugas_serial(r['dongeng'], r['ke'], 'id' if ch.get('language') == 'id' else 'en', main)
    akhir = ('This is the LAST PART of this tale. After the ending, the last scene shows the magic book opening at a new glowing page, without naming the next tale.' if r['akhir'] and r.get('dongeng') else
             'This is the SEASON FINALE: solve the big goal of the season in a satisfying way, then open one small new mystery in the last scene.' if r['akhir'] else
             'The episode solves one small problem, but the LAST scene stops at an exciting new question or danger (cliffhanger).')
    return (f'\n\nSERIES MEMORY (stay consistent with it, never contradict or repeat it):\n'
            f'- Main character (the host, also "host" in "speaker"): {a}. Best friend ("other": "friend"): {b}. Always call them by these names. '
            'Their personalities stay the same in every episode: the host is curious and brave but hasty, the friend is careful and clever, unless the memory shows otherwise.\n'
            + (f'- Season outline: {"; ".join(f"{i + 1}) {g}" for i, g in enumerate(r["semua"]))}\n' if r['semua'] else '')
            + f'- Story so far:\n{ingat}\n' + (f'- The previous episode ended like this, so START from here: {gantung}\n' if gantung else '')
            + f'\nTHIS IS EPISODE {r["no"]} (season {r["musim"]}, part {r["ke"]} of {r["dari"]}). {tugas}\n{akhir}\n'
            + ('- Scene 1 introduces who they are and what they want while something is already happening.\n' if r['no'] == 1 else
               '- Scene 1 reminds the viewer of the previous ending in at most 12 words and continues straight into the action.\n')
            + ('- "say" is exactly what the "speaker" says out loud, as live dialogue, or what the narrator tells. The best friend speaks in 2 to 4 scenes ("speaker": "friend" and "other": "friend"). Never write a character name or a stage direction before the line.\n' if main else
               '- Add to every scene: "speaker": "host" or "other". "say" is exactly what that character says out loud, as live dialogue in the first person. '
              'When "speaker" is "other", "other" must not be "none". Let the best friend speak in 2 to 4 scenes. Never write a character name or a stage direction before the line.\n'
              '- "other": "friend" is always the best friend. boss, mom and cat are guest characters, at most one guest per episode, and give a guest a role inside the story.\n'
              )
            + ('- "title": only the name of this episode, under 45 characters, without an episode number.\n'
              '- Add two top-level fields to the video: "recap": 2 sentences that tell what happened in this episode with names and important objects, and '
              '"cliffhanger": 1 sentence with the exact situation at the end. Both are your memory for the next episode.')
            + (pemeran.perintah(ch, bool(r.get('dongeng')), r['cast']) if main else ''))


def rapikan(v, r, bahasa):
    """Nomor episode di judul, pembicara yang sah, dan papan "Bersambung" di adegan terakhir."""
    t = re.sub(r'(?i)^\s*(episode|eps?\.?)\s*\d+\s*[:.\-]*\s*', '', str(v.get('title') or '')).strip()
    v['title'] = f"Eps {r['no']}: {t}" if t else f"Eps {r['no']}"
    for s in v['scenes'] if 'cast' not in v else []:  # dengan pemeran, pembicaranya sudah diatur pemeran.pasang
        s['speaker'] = 'other' if str(s.get('speaker')).lower() in ('other', 'friend') and str(s.get('other') or 'none').lower() not in ('none', 'product') else 'host'
    z = v['scenes'][-1]
    if not r['akhir']:
        z['prop'], z['sign'] = z['prop'] if z.get('prop') in pemeran.LATAR and 'cast' in v else 'none', TAMAT.get(bahasa, TAMAT['en'])
        if str(z.get('action')).lower() in ('sleep', 'fall', 'walk', 'run'):
            z['action'] = 'idle'
    return v


def catat(v, r):
    d = [e for e in baca() if e['no'] != r['no']]
    s = lambda x, n: re.sub(r'\s+', ' ', str(x or '')).strip()[:n]
    d.append({'no': r['no'], 'judul': s(v['title'], 90), 'ringkas': s(v.get('recap') or v.get('description') or v['title'], 500), 'gantung': s(v.get('cliffhanger') or v['scenes'][-1].get('say'), 300), **({'cast': [[c['name'], c['figure']] for c in v['cast']]} if v.get('cast') else {})})
    with open(BERKAS, 'w', encoding='utf-8') as f:
        json.dump({'episode': d[-SIMPAN:]}, f, ensure_ascii=False, indent=1)
