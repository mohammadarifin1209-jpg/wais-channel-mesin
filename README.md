# Parallel Earth Template

Mesin video "What If" otomatis. Setiap hari GitHub Actions:
1. meminta Gemini (gratis) menulis naskah dengan topik baru,
2. membuat suara (Kokoro), visual 3D/motion graphic, dan musik,
3. mengirim video MP4 + judul, deskripsi, hashtag ke Telegram, atau menyimpannya di rilis repo ini.

Dibuat lewat **PAPIBAKUL STUDIO** (otomatis). Untuk pasang manual:

## Pengaturan manual
1. Klik **Use this template**, buat repo **Public** (menit Actions gratis tanpa batas).
2. Edit `channel.json`: `brand` (nama channel), `videos_per_day`.
   Niche bebas: isi `"niche_mode": "custom"`, `"niche"` (topik channel), dan opsional `categories`, `tags`,
   `cta_comment`, `subscribe_line`. Memakai `prompt_niche.txt`. Mode `whatif` memakai format asli Parallel Earth (3D).
   Gaya visual niche bebas: `"visual": "cartoon"` (animasi 2D dengan karakter buatanmu, `daily_cartoon.py`) atau `"event"` (ilustrasi + footage stok).
   Animasi 2D menggambar latarnya sendiri, jadi tidak butuh `CF_ACCOUNT_ID` dan `CF_API_TOKEN`.
3. Settings > Secrets and variables > Actions, isi:
   - `GEMINI_API_KEY` (aistudio.google.com)
   - `TELEGRAM_BOT_TOKEN` (@BotFather; kirim /start ke botmu)
   - `TELEGRAM_CHAT_ID`
     Tanpa Telegram: isi `"kirim": "proyek"` di `channel.json`. Videonya masuk ke **Releases**, daftarnya ke `hasil.json`, dan tampil di halaman Proyek PAPIBAKUL STUDIO.
   - opsional: `PIXABAY_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`
4. Tab Actions > Daily Videos > Run workflow.

Jadwal ada di `.github/workflows/daily.yml` (waktu UTC; WIB = UTC+7).

## Karakter utama (animasi 2D)

Blok `character` di `channel.json`. Semua kolom opsional, yang kosong memakai bawaan:

| Kolom | Isi |
|---|---|
| `gaya` | `mini` (mungil bulat), `datar` (datar modern), `kertas` (gunting kertas), `coret` (coret tangan) |
| `tokoh` | `orang`, `kucing`, `beruang`, `kelinci`, `polos` (dasar untuk dirakit) |
| `rambut` | `pendek`, `panjang`, `hijab`, `topi`, `botak` (hanya untuk orang) |
| `mata` | `titik`, `bulat`, `senyum` |
| `kepala` 20-58, `tinggi` 30-84, `lebar` 16-40, `garis` 0-5 | ukuran |
| `kotak` 0-1 | kepala bulat sampai kotak |
| `motif`, `warna_motif` | corak baju: `polos`, `garis`, `belang`, `bintik`, `kotak` |
| `bagian` | bagian rakitan, paling mudah dibuat dari PAPIBAKUL STUDIO. Daftar bagian siap pakai ada di `mesin2d/bagian.json` |
| `kulit`, `baju`, `celana`, `helai` | warna `#RRGGBB` (`helai` = rambut, hijab, atau topi) |

Tokoh pendukung (bos, teman, ibu, kucing) mengikuti gaya yang sama dengan warna berbeda.
Musik: `"music": "ceria"`, `"santai"`, atau `"tanpa"`. Suara Inggris: `"voice"` (misalnya `am_puck`, `af_heart`).

Kode gambarnya ada di `mesin2d/`. Huruf di `mesin2d/huruf` berlisensi SIL Open Font License, salinan lisensinya ada di folder itu.

## Tema dan durasi (animasi 2D)

```json
"theme": "humor",        // humor | edu | belajar | ad | story | serial
"duration": 30,          // detik: 20 sampai 90
"product": {             // hanya untuk theme "ad"
  "name": "Kopi Gayo 250g", "about": "biji kopi arabika sangrai medium",
  "benefits": ["aroma kuat", "tidak pahit"], "audience": "pecinta kopi rumahan",
  "price": "Rp75.000", "cta": "Klik link di bio"
}
```
Bentuk layar: isi `"layar": "horizontal"` untuk 16:9 (video YouTube biasa). Kosong berarti tegak 9:16.

- `humor`: relatable dan lucu (bawaan). `edu`: fakta dan penjelasan. `serial`: kisah bersambung, tokohnya di `"tokoh"` dan `"sahabat"`, ingatan ceritanya di `serial.json`. Tema `story` dan `serial` bisa memakai `"sumber": "dongeng"` dengan `"dongeng"`: `nusantara`, `dunia`, atau `campuran` (daftarnya di `dongeng.py`). `belajar`: pelajaran singkat dengan contoh dan kuis, isi juga `"level"`: `anak`, `remaja`, atau `umum`. `story`: cerita pendek beralur. `ad`: iklan produk.
- Iklan memakai hanya fakta dari `product`. Naskah dilarang membuat ulasan, angka, diskon, atau klaim kesehatan yang tidak ada di sana.
- Video makin panjang, makin lama render di GitHub Actions.

## Bahasa video (Inggris atau Indonesia)

`channel.json` punya `"language": "en"` (bawaan) atau `"id"`, plus `"tts_voice"` untuk bahasa Indonesia.

- **Inggris:** suara Kokoro, gratis, jalan di runner GitHub.
- **Indonesia:** naskah, caption, dan subtitle ditulis Gemini dalam bahasa Indonesia, suara dari **Gemini TTS** memakai
  `GEMINI_API_KEY` yang sama (`tts_gemini.py`). Kokoro tidak punya suara Indonesia, dan model Kokoro tidak diunduh untuk mode ini.
- Hanya untuk animasi 2D. Format What If dan gaya "ilustrasi AI + footage" tetap Inggris.
- Model TTS Gemini masih berstatus preview. Nama model dan kuota gratisnya bisa berubah. Untuk memaksa model tertentu isi
  `"tts_model"` di `channel.json`. Kalau kuota habis, run berhenti dengan pesan di Telegram, bukan diam-diam pindah ke suara Inggris.
- Suara Indonesia dari Piper/MMS sengaja tidak dipakai: lisensi datasetnya non-komersial (CC BY-NC-SA / CC BY-NC).

## Unggah otomatis ke YouTube (opsional)

Isi tiga secret repo ini untuk mengaktifkannya: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Ketiganya kosong = video hanya dikirim ke Telegram.

- Video diunggah **privat**, lalu dijadwalkan tayang (WIB) lewat `YT_SLOTS` (default `19:00,07:00,23:00,15:00,11:00`). Selama masih privat kamu bisa menghapusnya.
- Status unggahan (berhasil, jadwal, tautan, atau gagal) ada di keterangan video di Telegram.
- Kategori dari `youtube_category` di `channel.json` (default 22). Berlaku untuk animasi 2D. Gaya What If memakai kode unggah bawaannya sendiri.

**Cara mendapat tiga kunci.** Langkah ini dari pengetahuan umum tentang Google Cloud dan belum diuji di sini. Tampilan Google bisa berubah.
1. Buka console.cloud.google.com, buat proyek baru.
2. APIs & Services, Library, cari **YouTube Data API v3**, klik Enable.
3. Layar persetujuan OAuth: tipe **External**, isi nama aplikasi dan emailmu, tambahkan scope `.../auth/youtube.upload`, lalu **Publish app** (status "In production"). Kalau dibiarkan "Testing", token mati dalam 7 hari.
4. Credentials, Create credentials, OAuth client ID, tipe **Web application**, Authorized redirect URI: `https://developers.google.com/oauthplayground`. Salin Client ID dan Client secret.
5. Buka developers.google.com/oauthplayground, ikon roda gigi, centang **Use your own OAuth credentials**, tempel keduanya. Di Step 1 pilih scope `https://www.googleapis.com/auth/youtube.upload`, Authorize APIs, masuk dengan akun pemilik channel (kalau muncul peringatan "belum diverifikasi", pilih Advanced lalu lanjutkan). Di Step 2 klik **Exchange authorization code for tokens**, salin **Refresh token**.

**Hal yang perlu kamu tahu.**
- Kode unggah ini sudah terbukti berjalan di channel milik pembuat mesin. Proyek Google yang baru dibuat pengguna belum diuji satu per satu. Halaman bantuan YouTube menyebut unggahan lewat layanan API yang belum diverifikasi bisa dikunci privat, sedangkan halaman kuota menyebut proyek yang belum diaudit boleh mengunggah publik dan tidak publik. Kalau videomu tetap privat setelah jadwal lewat, cek status proyek Google-mu dan hubungi pembuat mesin.
- Halaman kuota (salinan tersimpan) menyebut unggahan punya jatah sendiri sekitar 100 per hari. Itu jauh di atas kebutuhan 1 sampai 6 video per hari.
- Kalau token mati (`invalid_grant`), mesin tetap mengirim video ke Telegram dan memberi tahu di keterangan. Buat token baru lalu ganti secret `YT_REFRESH_TOKEN`.

## Karakter dari gambar sendiri

Kalau karakternya diunggah, gambarnya ada di `karakter/depan.png` dan `karakter/samping.png` (PNG transparan, tampak samping menghadap kanan). Titik mulut dan mata diatur di blok `character.gambar` pada `channel.json`. Kalau berkasnya hilang atau rusak, mesin memakai karakter bawaan. Repo ini publik, jadi gambarnya bisa dilihat orang lain.

## Tampilan 3D

Isi `"render": "3d"` di `channel.json` untuk mengubah animasi karakter jadi 3D, atau hapus barisnya untuk kembali ke 2D. Karakter, naskah, suara, musik, dan teksnya tetap sama.

- Render 3D jauh lebih lama: video 30 detik sekitar 15 menit di GitHub, versi 2D cukup beberapa menit. Karena itu panjangnya dibatasi 60 detik, dan sebaiknya paling banyak 2 video per hari.
- Kalau render 3D gagal, video hari itu otomatis dibuat versi 2D.
- Karakter dari gambar unggahan hanya bisa 2D.
