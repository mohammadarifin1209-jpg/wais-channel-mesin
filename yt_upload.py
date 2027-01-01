"""Unggah otomatis ke YouTube (opsional) untuk mode animasi 2D.

Aktif hanya kalau tiga secret repo terisi: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Jam tayang (WIB) dari YT_SLOTS, default 19:00,07:00,23:00,15:00,11:00. Video diunggah PRIVAT lalu dijadwalkan
lewat publishAt, jadi masih bisa dihapus sebelum tayang. Kategori dari channel.json "youtube_category" (default 22).
"""
import datetime
import json
import os
import re
import time

import requests

TOKEN_URL = 'https://oauth2.googleapis.com/token'
UPLOAD_URL = 'https://www.googleapis.com/upload/youtube/v3/videos'
FATAL = ('invalid_grant', 'quotaExceeded', 'uploadLimitExceeded', 'unauthorized_client', 'invalid_client')


def creds():
    return tuple(os.environ.get(k, '').strip() for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'))


def enabled():
    return all(creds())


def access_token():
    cid, secret, refresh = creds()
    r = requests.post(TOKEN_URL, timeout=30, data={'client_id': cid, 'client_secret': secret,
                                                   'refresh_token': refresh, 'grant_type': 'refresh_token'})
    if r.status_code != 200:
        raise RuntimeError(f'token YouTube {r.status_code}: {r.text[:200]}')
    return r.json()['access_token']


def slots():
    raw = os.environ.get('YT_SLOTS') or '19:00,07:00,23:00,15:00,11:00'
    out = [x.strip() for x in raw.split(',') if re.fullmatch(r'\d{1,2}:\d{2}', x.strip())]
    return out or ['19:00']


def publish_time(slot, now_utc=None):
    """Jam tayang WIB berikutnya untuk slot 'HH:MM' yang paling cepat 45 menit lagi. Hasil: (utc, wib)."""
    h, m = (int(x) for x in slot.split(':'))
    now = (now_utc or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)) + datetime.timedelta(hours=7)
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    while t < now + datetime.timedelta(minutes=45):
        t += datetime.timedelta(days=1)
    return t - datetime.timedelta(hours=7), t


def tags_from(hashtags, brand):
    tags = [w.lstrip('#') for w in re.split(r'[\s,]+', hashtags or '') if w.strip('#')]
    return list(dict.fromkeys(tags + [brand]))[:15]


def upload(path, title, desc, tags, slot, lang='en', category='22', log=print, anak=False):
    when_utc, when_wib = publish_time(slot)
    body = {'snippet': {'title': title[:100], 'description': desc[:4900], 'tags': tags, 'categoryId': str(category),
                        'defaultLanguage': lang, 'defaultAudioLanguage': lang},
            'status': {'privacyStatus': 'private', 'publishAt': when_utc.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
                       'selfDeclaredMadeForKids': bool(anak), 'embeddable': True}}
    size = os.path.getsize(path)
    last = None
    for attempt in range(3):
        try:
            tok = access_token()
            r = requests.post(UPLOAD_URL, timeout=60,
                              params={'uploadType': 'resumable', 'part': 'snippet,status', 'notifySubscribers': 'true'},
                              headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json; charset=UTF-8',
                                       'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)},
                              data=json.dumps(body))
            if r.status_code != 200:
                raise RuntimeError(f'init {r.status_code}: {r.text[:300]}')
            with open(path, 'rb') as f:
                r = requests.put(r.headers['Location'], data=f, timeout=1800,
                                 headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'video/mp4',
                                          'Content-Length': str(size)})
            if r.status_code not in (200, 201):
                raise RuntimeError(f'upload {r.status_code}: {r.text[:300]}')
            vid = r.json()['id']
            log('youtube diunggah', vid, 'tayang', f'{when_wib:%Y-%m-%d %H:%M} WIB')
            return vid, when_wib
        except Exception as e:
            last = e
            log('youtube percobaan', attempt + 1, 'gagal:', str(e)[:200])
            if any(k in str(e) for k in FATAL):
                break
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(str(last)[:400])


def short(path, v, idx, brand, ch, lang, log=print):
    """Unggah satu video (Shorts) dari naskah v. Mengembalikan (id_video, waktu_tayang_wib)."""
    title = str(v.get('title') or brand).strip()
    datar = ch.get('layar') == 'horizontal'  # Shorts hanya untuk video tegak
    if datar:
        v = dict(v, hashtags=re.sub(r'(?i)#shorts?\b', '', str(v.get('hashtags') or '')).strip()); title = re.sub(r'(?i)\s*#shorts?\b', '', title).strip() or brand
    elif '#shorts' not in title.lower() and len(title) < 90:
        title += ' #shorts'
    anak = ch.get('theme') in ('belajar', 'serial', 'story') and ch.get('level') == 'anak'  # aturan YouTube: video untuk anak wajib ditandai, dan anak tidak diajak berkomentar
    parts = [str(v.get('description') or '').strip(), '' if anak else str(ch.get('cta_comment') or '').strip(),
             '' if anak else str(ch.get('subscribe_line') or '').strip(), str(v.get('hashtags') or '').strip()]
    desc = '\n\n'.join(p for p in parts if p)
    sl = slots()
    return upload(path, title, desc, tags_from(v.get('hashtags', ''), brand), sl[(idx - 1) % len(sl)],
                  lang=lang, category=str(ch.get('youtube_category') or {'belajar': '27', 'serial': '1'}.get(ch.get('theme'), '22')), log=log, anak=anak)


def status_line(path, v, idx, brand, ch, lang, log=print):
    """Teks status untuk keterangan Telegram. Kosong kalau YouTube tidak diaktifkan. Tidak pernah melempar error."""
    if not enabled():
        return ''
    try:
        vid, when = short(path, v, idx, brand, ch, lang, log)
        return f'✅ YouTube: dijadwalkan {when:%d-%m %H:%M} WIB (privat sampai jadwal)\nhttps://youtu.be/{vid}'
    except Exception as e:
        msg = str(e)
        hint = ''
        if 'invalid_grant' in msg:
            hint = ' Token YouTube kedaluwarsa atau dicabut: buat token baru, lalu ganti secret YT_REFRESH_TOKEN di repo.'
        elif 'quotaExceeded' in msg or 'uploadLimitExceeded' in msg:
            hint = ' Jatah unggah YouTube hari ini habis.'
        return f'⚠️ Upload YouTube gagal: {msg[:160]}.{hint} Upload manual dari video ini.'
