"""Daftar dongeng dan legenda untuk tema Cerita dan Serial ("sumber": "dongeng" di channel.json).

Semuanya cerita rakyat atau karya lama yang sudah bebas dipakai. Ceritanya diambil dari versi tradisionalnya, bukan dari versi film.
Isi tiap baris: judul Indonesia | judul Inggris | asal | 1 = tidak dipakai untuk penonton anak.
"""
import random

NUSANTARA = """Timun Mas | Timun Mas, the Golden Cucumber Girl | Jawa Tengah
Malin Kundang | Malin Kundang | Sumatra Barat
Bawang Merah dan Bawang Putih | Bawang Merah and Bawang Putih | Nusantara
Lutung Kasarung | Lutung Kasarung, the Magic Langur | Jawa Barat
Keong Mas | The Golden Snail | Jawa Timur
Roro Jonggrang dan Seribu Candi | Roro Jonggrang and the Thousand Temples | Jawa Tengah
Asal-usul Danau Toba | The Origin of Lake Toba | Sumatra Utara
Kancil dan Buaya | The Mouse Deer and the Crocodiles | Nusantara
Kancil dan Pak Tani | The Mouse Deer and the Farmer | Nusantara
Ande-Ande Lumut | Ande-Ande Lumut | Jawa Timur
Cindelaras dan Ayam Jagonya | Cindelaras and His Magic Rooster | Jawa Timur
Batu Menangis | The Crying Stone | Kalimantan Barat
La Dana dan Kerbaunya | La Dana and His Buffalo | Toraja, Sulawesi Selatan
Telaga Warna | The Lake of Colors | Jawa Barat
Situ Bagendit | Lake Bagendit | Jawa Barat
Baru Klinting dan Rawa Pening | Baru Klinting and Lake Rawa Pening | Jawa Tengah
Sura dan Baya | The Shark and the Crocodile | Surabaya, Jawa Timur
Ciung Wanara | Ciung Wanara | Jawa Barat
Si Kelingking | Little Finger Boy | Bangka Belitung
Semangka Emas | The Golden Watermelon | Kalimantan Barat
Joko Kendil | Joko Kendil, the Cooking Pot Boy | Jawa Tengah
Asal-usul Raja Ampat | The Origin of Raja Ampat | Papua Barat Daya
Sangkuriang dan Tangkuban Perahu | Sangkuriang and the Upturned Boat Mountain | Jawa Barat | 1"""

DUNIA = """Cinderella | Cinderella | Prancis, versi Perrault
Si Kerudung Merah | Little Red Riding Hood | Eropa, versi Grimm
Hansel dan Gretel | Hansel and Gretel | Jerman, versi Grimm
Putri Salju | Snow White | Jerman, versi Grimm
Putri Tidur | Sleeping Beauty | Prancis, versi Perrault
Rapunzel | Rapunzel | Jerman, versi Grimm
Pangeran Katak | The Frog Prince | Jerman, versi Grimm
Rumpelstiltskin | Rumpelstiltskin | Jerman, versi Grimm
Musisi Kota Bremen | The Town Musicians of Bremen | Jerman, versi Grimm
Tukang Sepatu dan Peri | The Elves and the Shoemaker | Jerman, versi Grimm
Kucing Bersepatu Bot | Puss in Boots | Prancis, versi Perrault
Jack dan Pohon Kacang | Jack and the Beanstalk | Inggris
Tiga Babi Kecil | The Three Little Pigs | Inggris
Robin Hood | Robin Hood | Inggris
Raja Arthur dan Pedang di Batu | King Arthur and the Sword in the Stone | Inggris
Itik Buruk Rupa | The Ugly Duckling | Denmark, Andersen
Baju Baru Kaisar | The Emperor's New Clothes | Denmark, Andersen
Putri dan Kacang Polong | The Princess and the Pea | Denmark, Andersen
Thumbelina | Thumbelina | Denmark, Andersen
Ratu Salju | The Snow Queen | Denmark, Andersen
Peniup Seruling dari Hamelin | The Pied Piper of Hamelin | Jerman
Pinokio | Pinocchio | Italia, Collodi 1883
Aladin dan Lampu Ajaib | Aladdin and the Magic Lamp | Seribu Satu Malam
Ali Baba dan Gua Harta | Ali Baba and the Treasure Cave | Seribu Satu Malam
Sinbad si Pelaut | Sinbad the Sailor | Seribu Satu Malam
Kelinci dan Kura-Kura | The Tortoise and the Hare | Yunani, Aesop
Semut dan Belalang | The Ant and the Grasshopper | Yunani, Aesop
Singa dan Tikus | The Lion and the Mouse | Yunani, Aesop
Anak Gembala dan Serigala | The Boy Who Cried Wolf | Yunani, Aesop
Angsa Bertelur Emas | The Goose That Laid the Golden Eggs | Yunani, Aesop
Kuda Troya | The Trojan Horse | Yunani kuno
Momotaro si Anak Persik | Momotaro the Peach Boy | Jepang
Issun Boshi si Kecil Pemberani | Issun Boshi, the One-Inch Boy | Jepang
Mulan | The Ballad of Mulan | Tiongkok
Anansi si Laba-Laba | Anansi the Spider | Afrika Barat
Vasilisa dan Baba Yaga | Vasilisa and Baba Yaga | Rusia"""

BAGIAN = 4  # satu dongeng di tema Serial dibagi menjadi 4 episode


def aktif(ch):
    return ch.get('sumber') == 'dongeng' and ch.get('theme') in ('story', 'serial')


def _urai(teks, anak):
    out = []
    for b in teks.splitlines():
        k = [x.strip() for x in b.split('|')]
        if not (anak and len(k) > 3):
            out.append({'id': k[0], 'en': k[1], 'asal': k[2]})
    return out


def daftar(ch):
    """Urutan dongeng milik channel ini: diacak sekali menurut nama channelnya, jadi tidak berulang sebelum semuanya terpakai."""
    anak = ch.get('level') == 'anak'; r = random.Random('dongeng:' + str(ch.get('brand') or ''))
    a, b = _urai(NUSANTARA, anak), _urai(DUNIA, anak); r.shuffle(a); r.shuffle(b)
    if ch.get('dongeng') == 'nusantara':
        return a
    if ch.get('dongeng') == 'dunia':
        return b
    campur = [x for p in zip(a, b) for x in p]; return campur + a[len(b):] + b[len(a):]


def ke(ch, n):
    d = daftar(ch); return dict(d[n % len(d)], ulang=n // len(d))


def sebut(x, bahasa):
    return f"{x['id' if bahasa == 'id' else 'en']} (traditional tale, origin: {x['asal']})" + (' told from a different character\'s point of view this time' if x.get('ulang') else '')


SETIA = ('Follow the traditional version people know: its main events, in order, and its ending. Use only the old folk version. '
         'Never use names, songs, sidekicks, costumes or scenes that were invented by modern films or series. '
         'If a traditional detail is cruel or frightening, tell it in a gentle, non-graphic way.')
"""Aturan kesetiaan cerita, dipakai di kedua tema."""


def aturan_cerita(anak, pemeran=False):
    return ('\n\nTRADITIONAL TALE RULES (these WIN over the story rules above):\n- ' + SETIA +
            ('\n- The characters of the tale are played by the cast and keep their traditional names. The host tells the story.' if pemeran else
             '\n- The host plays the main character of the tale. The other important characters appear through "other" and are called by their traditional names in "say". A light narrator voice may connect the scenes.') +
            '\n- "title" contains the name of the tale.\n- The last scene says the lesson of the tale in one simple sentence'
            + ('.' if anak else ', followed by a question to the viewer.') + '\n- The first scene starts in the middle of something exciting, never with "once upon a time".')


def tugas_serial(x, k, bahasa, pemeran=False):
    """Tugas satu episode: dua tokoh tetap masuk ke dalam dongeng lewat buku ajaib."""
    langkah = ['they are pulled into the tale, meet its main character, and see the problem begin', 'the problem of the tale grows and they try to help',
               'the darkest moment of the tale, everything seems lost', 'the tale reaches its known ending, they say its lesson, and the book brings them home']
    return (f'The host and the best friend own a magic book that pulls them inside old tales. This season they are inside: {sebut(x, bahasa)}. '
            f'Part {k} of {BAGIAN}: {langkah[k - 1]}. {SETIA} '
            + ('The traditional characters of this tale are played by the cast and keep their own names. ' if pemeran else
               'The traditional characters of this tale keep their own names and appear through "other": "boss", "mom" or "cat"; at most two of them per episode. ') +
            'The two friends help and comment, but they do not change the ending.')
