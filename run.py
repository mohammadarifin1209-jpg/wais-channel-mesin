"""Pengatur jalan: memilih mesin sesuai channel.json.
visual = "cartoon"  -> daily_cartoon.py (animasi 2D, karakter bisa diatur)
lainnya            -> daily.py (format What If / ilustrasi + footage)
"""
import json
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
try:
    CH = json.load(open(os.path.join(ROOT, 'channel.json'), encoding='utf-8'))
except Exception:
    CH = {}

if CH.get('niche_mode') == 'custom' and CH.get('visual', 'cartoon') == 'cartoon':
    if (os.environ.get('MODE') or 'auto').lower() in ('compile',):
        print('Mode animasi 2D tidak punya video kompilasi, dilewati.')
        sys.exit(0)
    if CH.get('render') == 'flow':  # klip dibuat pembeli di Google Flow, mesin mengirim naskah dan prompt lalu merakitnya (flow.yml)
        sys.argv = ['flow.py', 'paket']
        runpy.run_path(os.path.join(ROOT, 'flow.py'), run_name='__main__')
        sys.exit(0)
    runpy.run_path(os.path.join(ROOT, 'daily_cartoon.py'), run_name='__main__')
else:
    runpy.run_path(os.path.join(ROOT, 'daily.py'), run_name='__main__')
