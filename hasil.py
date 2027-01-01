"""Untuk pembeli tanpa Telegram ("kirim": "proyek" di channel.json).

Videonya disimpan sebagai berkas rilis di repo ini (satu rilis per bulan), daftarnya ditulis ke hasil.json.
Halaman Proyek di PAPIBAKUL STUDIO membaca hasil.json itu. Kegagalan mesin juga dicatat di sana.
Env: GITHUB_TOKEN dan GITHUB_REPOSITORY (sudah ada di GitHub Actions).
"""
import datetime
import json
import os
import re
import time

import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
BERKAS = os.environ.get('HASIL_FILE') or os.path.join(ROOT, 'hasil.json')
API = os.environ.get('GH_API', 'https://api.github.com')
SIMPAN = 30  # jumlah video yang ditampilkan di daftar. Berkas videonya sendiri tidak pernah dihapus


def aktif(ch):
    return str(ch.get('kirim') or '').lower() == 'proyek' and ch.get('render') != 'flow'


def _wib():
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)


def baca():
    try:
        d = json.load(open(BERKAS, encoding='utf-8'))
        return {'pesan': d.get('pesan') if isinstance(d.get('pesan'), dict) else None, 'video': [v for v in d.get('video') or [] if isinstance(v, dict)]}
    except (OSError, ValueError, AttributeError):
        return {'pesan': None, 'video': []}


def _tulis(d):
    with open(BERKAS, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def catat(teks):
    """Pesan terakhir dari mesin, misalnya penyebab gagal. '' menghapus pesan lama."""
    d = baca()
    teks = re.sub(r'\s+', ' ', str(teks or '')).strip()[:400]
    d['pesan'] = {'teks': teks, 'waktu': _wib().strftime('%Y-%m-%dT%H:%M:%S+07:00')} if teks else None
    _tulis(d)


def jelas(galat):
    """Kalimat yang dimengerti pembeli dari galat teknis."""
    g = re.sub(r'^\w*(Error|Exception): ', '', str(galat or ''))
    if re.search(r'429|RESOURCE_EXHAUSTED|quota', g, re.I) and not re.search('youtube', g, re.I):
        return 'Jatah gratis Gemini-mu hari ini habis. Mesin mencoba lagi di jadwal berikutnya. Jatahnya kembali sekitar jam 14.00 sampai 15.00 WIB.'
    if re.search(r'API key|API_KEY_INVALID|PERMISSION_DENIED|\b40[13]\b', g, re.I):
        return 'Kunci Gemini-mu ditolak Google. Buat kunci baru, lalu ganti GEMINI_API_KEY di GitHub: Settings, Secrets and variables, Actions.'
    return g


def _kepala(**k):
    return dict({'Authorization': 'Bearer ' + os.environ.get('GITHUB_TOKEN', '').strip(), 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}, **k)


def _rilis(repo):
    """Rilis bulan ini. Dipisah per bulan, karena GitHub membatasi 1.000 berkas per rilis."""
    tag = 'hasil-' + _wib().strftime('%Y-%m')
    r = requests.get(f'{API}/repos/{repo}/releases/tags/{tag}', headers=_kepala(), timeout=30)
    if r.status_code == 404:
        r = requests.post(f'{API}/repos/{repo}/releases', headers=_kepala(), timeout=30,
                          json={'tag_name': tag, 'name': 'Video ' + _wib().strftime('%m/%Y'), 'body': 'Video buatan mesin ini. Daftarnya juga tampil di halaman Proyek PAPIBAKUL STUDIO.'})
    r.raise_for_status()
    return r.json()


def _nama(judul):
    s = re.sub(r'[^a-z0-9]+', '-', str(judul).lower()).strip('-')[:50].strip('-') or 'video'
    return _wib().strftime('%Y%m%d-%H%M%S-') + s + '.mp4'


def unggah(path, judul):
    """Simpan satu video. Hasilnya alamat unduhnya."""
    repo, galat = os.environ.get('GITHUB_REPOSITORY', ''), None
    for coba in range(3):
        try:
            tujuan = _rilis(repo)['upload_url'].split('{')[0]
            with open(path, 'rb') as f:
                r = requests.post(tujuan, params={'name': _nama(judul)}, headers=_kepala(**{'Content-Type': 'video/mp4', 'Content-Length': str(os.path.getsize(path))}), data=f, timeout=900)
            r.raise_for_status()
            return r.json()['browser_download_url']
        except (requests.RequestException, KeyError, ValueError) as e:
            galat = e
            time.sleep(float(os.environ.get('HASIL_JEDA', 10)) * (coba + 1))
    raise RuntimeError('GitHub menolak berkas videonya (' + str(getattr(getattr(galat, 'response', None), 'status_code', '') or type(galat).__name__) + ')')


def simpan(path, judul, teks='', yt='', log=print):
    """Simpan video dan masukkan ke daftar. Tidak pernah melempar error: videonya masih ada di artifact GitHub selama 7 hari."""
    try:
        url = unggah(path, judul)
    except Exception as e:
        log('simpan hasil gagal:', e)
        catat(f'Video "{str(judul)[:80]}" sudah jadi, tapi belum tersimpan ke sini. {e}. Ambil dari GitHub: buka run terakhir, bagian Artifacts, paling lambat 7 hari.')
        return False
    d = baca()
    d['video'] = ([{'judul': str(judul).strip()[:150], 'teks': str(teks).strip()[:1500], 'yt': str(yt).strip()[:400], 'url': url,
                    'mb': round(os.path.getsize(path) / 1048576, 1), 'waktu': _wib().strftime('%Y-%m-%dT%H:%M:%S+07:00')}] + d['video'])[:SIMPAN]
    d['pesan'] = None
    _tulis(d)
    log('hasil disimpan:', url)
    return True
