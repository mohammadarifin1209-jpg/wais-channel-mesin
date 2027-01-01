// Merender semua gambar satu video. Masukan: berkas rencana JSON. Keluaran (stdout): untuk tiap gambar, 4 bita panjang lalu JPEG, berurutan.
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('./node_modules/playwright-core');
const HURUF = path.join(__dirname, '..', 'mesin2d', 'huruf');
const rencana = JSON.parse(fs.readFileSync(process.argv[2])), KERJA = Math.max(1, +(process.env.KERJA || Math.max(1, Math.floor(require('os').cpus().length / 2)))), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const HF = fs.readdirSync(HURUF), cari = q => HF.find(f => f.toLowerCase().includes(q) && f.endsWith('.ttf')), HJ = JSON.stringify({ 'Lilita One': cari('lilita'), 'Poppins ExtraBold': cari('poppins'), 'Paytone One': cari('paytone'), 'Patrick Hand': cari('patrick') });
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/huruf.json') { r.writeHead(200, { 'content-type': 'application/json' }); return r.end(HJ); } const p = u.startsWith('/huruf/') ? path.join(HURUF, path.basename(u)) : path.join(__dirname, u); if (!(p.startsWith(__dirname) || p.startsWith(HURUF)) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
const CHROME = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser'].find(f => fs.existsSync(f));
// Pekerjaan dibagi potongan 24 gambar, supaya beberapa jendela bekerja bersamaan tapi hasilnya tetap berurutan
const TUGAS = []; rencana.adegan.forEach((a, si) => { for (let f = 0; f < a.nf; f += 24) TUGAS.push({ si, f0: f, f1: Math.min(a.nf, f + 24) }); });
const hasil = new Map(); let keluar = 0, ambil = 0, bangun = [];
const tulis = b => new Promise(ok => { process.stdout.write(b) ? ok() : process.stdout.once('drain', ok); });
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const b = await chromium.launch({ executablePath: CHROME, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
  const satu = async () => {
    const p = await (await b.newContext()).newPage(); p.on('pageerror', e => { console.error('GALAT', e.message); process.exit(3); }); await p.goto('http://127.0.0.1:' + srv.address().port + '/halaman.html'); await p.waitForFunction(() => window.siap, null, { timeout: 120000 }); await p.evaluate(r => window.mulai(r), rencana);
    while (ambil < TUGAS.length) { const n = ambil++, q = TUGAS[n]; while (n - keluar > KERJA * 3) await new Promise(r => setTimeout(r, 40)); const G = await p.evaluate(q => window.potongan(q.si, q.f0, q.f1), q); hasil.set(n, G.map(s => Buffer.from(s, 'base64'))); bangun.splice(0).forEach(f => f()); }
  };
  const tim = Promise.all([...Array(KERJA)].map(satu));
  while (keluar < TUGAS.length) { if (!hasil.has(keluar)) { await Promise.race([new Promise(r => bangun.push(r)), tim.then(() => new Promise(r => setTimeout(r, 5)))]); continue; } for (const g of hasil.get(keluar)) { const n = Buffer.alloc(4); n.writeUInt32BE(g.length); await tulis(n); await tulis(g); } hasil.delete(keluar); keluar++; }
  await tim; await b.close(); srv.close();
})().catch(e => { console.error('GALAT', e.message); process.exit(2); });
