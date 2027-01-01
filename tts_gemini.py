"""Suara Gemini TTS (dipakai untuk bahasa Indonesia). Memakai kunci Gemini milik pengguna, tanpa kunci baru.

make_tts(key) -> tts(text, voice, speed) -> float32 mono @24 kHz (sama dengan antarmuka Kokoro di mesin).
Kecepatan (speed) diabaikan: Gemini TTS tidak punya pengaturan kecepatan.

Model TTS Gemini masih berstatus preview dan namanya bisa berganti. Urutan model:
1) env GEMINI_TTS_MODEL atau channel.json "tts_model" (kalau diisi),
2) model preferensi yang ada di ListModels,
3) model lain yang namanya memuat "tts" dan mendukung generateContent (Flash dulu, Pro terakhir karena tanpa kuota gratis).
"""
import base64
import json
import re
import time

import numpy as np
import requests

API = 'https://generativelanguage.googleapis.com/v1beta'
PREFERRED = ['gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts']
VOICES = ['Kore', 'Puck', 'Zephyr', 'Charon', 'Fenrir', 'Aoede', 'Algieba', 'Sulafat', 'Vindemiatrix']
SR = 24000


def pick_models(key, forced='', session=None):
    """Daftar model TTS untuk dicoba, berurutan."""
    s = session or requests
    out = [forced.replace('models/', '')] if forced else []
    try:
        r = s.get(API + '/models?pageSize=200', headers={'x-goog-api-key': key}, timeout=30)
        r.raise_for_status()
        names = [m['name'].replace('models/', '') for m in r.json().get('models', [])
                 if 'tts' in m.get('name', '') and 'generateContent' in (m.get('supportedGenerationMethods') or ['generateContent'])]
    except Exception:
        names = []
    for p in PREFERRED:
        if p in names and p not in out:
            out.append(p)
    rest = sorted((n for n in names if n not in out), key=lambda n: ('pro' in n, 'preview' not in n, n))
    out += rest
    if not out:  # ListModels gagal: tetap coba nama yang dikenal
        out = list(PREFERRED)
    return out


def _decode(j):
    """Ambil PCM dari respons generateContent -> float32 @24 kHz."""
    for cand in j.get('candidates') or []:
        for part in (cand.get('content') or {}).get('parts') or []:
            d = part.get('inlineData') or part.get('inline_data')
            if d and d.get('data'):
                mime = str(d.get('mimeType') or d.get('mime_type') or '')
                raw = base64.b64decode(d['data'])
                if raw[:4] == b'RIFF':
                    raw = raw[44:]
                m = re.search(r'rate=(\d+)', mime)
                rate = int(m.group(1)) if m else SR
                a = np.frombuffer(raw[:len(raw) // 2 * 2], dtype='<i2').astype(np.float32) / 32768.0
                if rate != SR and len(a):
                    n = int(len(a) * SR / rate)
                    a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
                return a
    return None


def _retry_delay(resp, attempt):
    try:
        for d in resp.json().get('error', {}).get('details', []):
            m = re.match(r'(\d+(?:\.\d+)?)s$', str(d.get('retryDelay', '')))
            if m:
                return min(90.0, float(m.group(1)) + 1)
    except Exception:
        pass
    return min(60.0, 8.0 * (attempt + 1))


def make_tts(key, forced_model='', log=print, session=None):
    s = session or requests
    models = pick_models(key, forced_model, s)
    log('Gemini TTS models to try:', models[:3])
    state = {'i': 0}

    def tts(txt, voice, speed):
        txt = str(txt).strip()
        v = voice if voice in VOICES else 'Kore'
        last = 'tidak ada model'
        while state['i'] < len(models):
            model = models[state['i']]
            for attempt in range(5):
                try:
                    r = s.post(f'{API}/models/{model}:generateContent', headers={'x-goog-api-key': key, 'Content-Type': 'application/json'},
                               data=json.dumps({'contents': [{'parts': [{'text': txt}]}],
                                                'generationConfig': {'responseModalities': ['AUDIO'],
                                                                     'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': v}}}}}),
                               timeout=120)
                except requests.RequestException as e:
                    last = type(e).__name__
                    time.sleep(3 * (attempt + 1))
                    continue
                if r.status_code == 200:
                    a = _decode(r.json())
                    if a is not None and len(a) > SR * 0.2:
                        return a
                    last = 'respons tanpa audio'
                    time.sleep(2)
                    continue
                last = f'HTTP {r.status_code}'
                if r.status_code == 429 and 'PerDay' in r.text:  # jatah harian habis: menunggu tidak ada gunanya
                    last = 'jatah harian habis'
                    break
                log(f'Gemini TTS: {model} {last}, percobaan {attempt + 1}')
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep(_retry_delay(r, attempt))
                    continue
                break  # 400/403/404: model ini tidak bisa dipakai, coba model berikutnya
            state['i'] += 1
            log(f'Gemini TTS: model {model} gagal ({last}), mencoba model berikutnya')
        raise RuntimeError(f'Suara Gemini gagal ({last}). Kuota TTS gratis mungkin habis atau modelnya berubah.')
    tts.versi = lambda: state['i']  # berubah kalau modelnya berganti
    return tts
