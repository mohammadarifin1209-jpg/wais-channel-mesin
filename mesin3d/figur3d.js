// Karakter 3D dari setelan yang sama dengan figur.py (2D): gaya, tokoh, rambut, mata, ukuran, warna.
// Satuan sama dengan 2D. Lantai y = 0, menghadap +z.
import * as THREE from 'three';
import { uraikan, bentuk, corak } from './bagian3d.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), { sin, cos, max, min, PI, sqrt, abs, hypot, atan2 } = Math;
const INK = '#2b2b29', halus = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const campur = (a, b, k) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), k).getHexString();

// Tiap gaya punya bahan sendiri: mainan vinil, boneka satin, kertas lipat, dan coretan bergaris tepi.
const tangga = (() => { const t = new THREE.DataTexture(new Uint8Array([196, 196, 236, 255]), 4, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
function bahan(gaya, w, o = {}) {
  const m = bahan0(gaya, w, o); if (o.peta) { m.map = o.peta; m.color.set('#ffffff'); } return m;
}
function bahan0(gaya, w, o) {
  if (o.polos) return new THREE.MeshBasicMaterial({ color: w });
  if (gaya === 'coret') return new THREE.MeshToonMaterial({ color: w, gradientMap: tangga });
  if (gaya === 'kertas') return new THREE.MeshStandardMaterial({ color: w, roughness: .95, flatShading: true });
  if (gaya === 'datar') return new THREE.MeshStandardMaterial({ color: w, roughness: o.licin ? .25 : .72 });
  return new THREE.MeshPhysicalMaterial({ color: w, roughness: o.licin ? .2 : .52, clearcoat: o.licin ? .8 : .12, clearcoatRoughness: .55 });
}

export function buat(C) {
  const { gaya } = C, h = +C.kepala, tb = +C.tinggi, w = +C.lebar, leg = tb * .75, sh = leg + tb, hy = sh + h * .82, hip = leg;
  const coret = gaya === 'coret', lipat = gaya === 'kertas', hewan = C.tokoh !== 'orang';
  const putih = coret && !C.warna_asli, kulit = putih ? '#ffffff' : C.kulit, celana = putih ? '#ffffff' : C.celana, seg = (a, b) => lipat ? max(5, Math.round(a / 5)) : a;
  const tepi = coret ? max(1.1, +C.garis * .75) : +C.garis * .6, G = new THREE.Group();

  function pasang(g, warna, induk, o = {}) {
    if (lipat && !o.kecil && g.index) g = g.toNonIndexed();
    if (lipat && !o.kecil) g.computeVertexNormals();
    const m = new THREE.Mesh(g, bahan(lipat && o.kecil ? 'datar' : gaya, warna, o)); m.castShadow = !o.kecil; m.receiveShadow = !o.kecil; induk.add(m);
    if (tepi && !o.kecil) { // garis tepi: badan digembungkan, hanya sisi dalamnya yang digambar
      const t = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide }));
      t.material.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `vec3 transformed = position + normalize(normal) * ${tepi.toFixed(2)};`); };
      t.material.customProgramCacheKey = () => 'tepi' + tepi.toFixed(2); m.add(t);
    }
    return m;
  }
  // bola yang ditekan per arah, dipakai kepala, rambut, dan hijab
  function bola(rx, ry, rz, f, a = 72, b = 48) {
    const n = v => lipat && f && v > 90 ? Math.round(v / 3.2) : seg(v), g = new THREE.SphereGeometry(1, n(a), n(b)), p = g.attributes.position, d = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) { d.fromBufferAttribute(p, i); const k = f ? f(d.x, d.y, d.z) : 1; p.setXYZ(i, d.x * rx * k, d.y * ry * k, d.z * rz * k); }
    g.computeVertexNormals(); jahit(g); return g;
  }
  // rapikan sambungan normal bola supaya tidak ada garis di belakang kepala
  function jahit(g) {
    const p = g.attributes.position, n = g.attributes.normal, M = new Map(), K = i => [0, 1, 2].map(k => Math.round(p.array[i * 3 + k] * 50)).join();
    for (let i = 0; i < p.count; i++) { const k = K(i), v = M.get(k) || V(0, 0, 0); v.add(V(n.getX(i), n.getY(i), n.getZ(i))); M.set(k, v); }
    for (let i = 0; i < p.count; i++) { const v = M.get(K(i)).clone().normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  }
  const taruh = (m, x, y, z, rx = 0, ry = 0, rz = 0) => { m.position.set(x, y, z); m.rotation.set(rx, ry, rz); return m; };
  const tabung = (titik, r, warna, induk, o = {}) => pasang(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(titik), o.n || seg(28), r, seg(o.s || 18)), warna, induk, o);
  const putar = (P, n = 48) => new THREE.LatheGeometry(P.map(q => new THREE.Vector2(...q)), seg(n));

  // ---- badan
  const badan = new THREE.Group(); badan.position.y = hip; G.add(badan);
  const kurva = new THREE.CatmullRomCurve3([V(0, -7, 0), V(w * .7, -6.5, 0), V(w * 1.03, -1.5, 0), V(w * 1.03, tb * .3, 0), V(w * .97, tb * .62, 0), V(w * .82, tb * .86, 0), V(w * .5, tb - .5, 0), V(0, tb + 1, 0)], false, 'catmullrom', .35);
  const gBadan = putar(kurva.getPoints(lipat ? 9 : 44).map(q => [max(0, q.x), q.y])); { const p = gBadan.attributes.position, v = gBadan.attributes.uv; for (let i = 0; i < p.count; i++) v.setY(i, max(0, min(1, p.getY(i) / tb))); }
  const b = pasang(gBadan, C.baju, badan, C.motif && C.motif !== 'polos' ? { peta: corak(C.motif, C.baju, C.warna_motif || '#ffffff', 2 * PI * w * .86 / tb) } : {}); b.scale.z = .74;
  // ---- kaki dan lengan: tabung lentur, posisinya diatur gerak()
  const kosong = () => new THREE.BufferGeometry(), badanLuar = new THREE.Group(); G.add(badanLuar);
  const kaki = [-1, 1].map(s => { const t = pasang(new THREE.SphereGeometry(1, 4, 4), celana, badanLuar), sp = pasang(bola(w * .42, 9, w * .62, (x, y, z) => y < -.35 ? .35 / max(.36, -y) * .98 + .02 : 1, 40, 28), INK, badanLuar, { licin: true }); return { s, t, sp, r: w * .31 }; });
  const lengan = [-1, 1].map(s => ({ s, t: pasang(new THREE.SphereGeometry(1, 4, 4), C.baju, badanLuar), tg: pasang(bola(w * .28, w * .28, w * .28, null, 32, 24), kulit, badanLuar), r: w * .225 }));
  function tekuk(m, P, r) {
    let g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P), lipat ? 5 : 20, r, lipat ? 6 : 16); if (lipat) { g = g.toNonIndexed(); g.computeVertexNormals(); }
    m.geometry.dispose(); m.geometry = g; m.children.forEach(k => { k.geometry = g; });
  }
  function tempurung(batas, tebal = 1.075) {
    const A = lipat ? 22 : 128, T = lipat ? 6 : 36, P = [], I = [], ujung = [[.03, 1.05], [.05, 1.01], [.035, .93]];
    for (let i = 0; i <= A; i++) {
      const f = i / A * 2 * PI, sx = sin(f), sz = cos(f); let y = 0; for (let n = 0; n < 6; n++) { const q = sqrt(1 - y * y); y = batas(sx * q, sz * q); }
      const O = Math.acos(y), R = []; for (let j = 0; j <= T; j++) R.push([O * j / T, tebal - .012 * (j / T) ** 6]); ujung.forEach(u => R.push([O + u[0], u[1]]));
      R.forEach(([o, r]) => P.push(sin(o) * sx * r * h, cos(o) * r * h, sin(o) * sz * r * h * tz));
    }
    const N = T + 1 + ujung.length; for (let i = 0; i < A; i++) for (let j = 0; j < N - 1; j++) { const a = i * N + j, b = a + N; I.push(a, a + 1, b, b, a + 1, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); jahit(g); return g;
  }
  // ---- kepala
  const leher = new THREE.Group(); leher.position.y = tb - 2; badan.add(leher); const K = new THREE.Group(); K.position.y = hy - hip - tb + 2; leher.add(K);
  const ty = hewan ? .92 : 1, tz = .96, muka = (x, y, naik = 0) => V(x, y, (kt > .12 ? max(0, 1 - abs(x / h) ** pk - abs(y / (h * ty)) ** pk) ** (1 / pk) : sqrt(max(0, 1 - (x / h) ** 2 - (y / (h * ty)) ** 2))) * h * tz + naik);
  const kt = +C.kotak || 0, pk = 2 + 6 * kt * kt + 2 * kt, siku = (x, y, z) => (abs(x) ** pk + abs(y) ** pk + abs(z) ** pk) ** (-1 / pk);
  if (kt > .12) pasang(bola(h, h * ty, h * tz, siku, 110, 80), kulit, K); else pasang(bola(h, h * ty, h * tz), kulit, K);
  if (C.tokoh === 'kucing') [-1, 1].forEach(s => {
    const f = new THREE.ConeGeometry(h * .36, h * .66, seg(40), 1), e = taruh(pasang(f, kulit, K), s * h * .6, h * .88, 0, 0, 0, -s * .32); e.scale.z = .5;
    if (!coret) { const d = taruh(pasang(new THREE.ConeGeometry(h * .23, h * .44, seg(40), 1), campur(kulit, '#ff9d9d', .55), e, { kecil: 1 }), 0, -h * .06, h * .16); d.scale.z = .5; }
  });
  if (C.tokoh === 'beruang') [-1, 1].forEach(s => { taruh(pasang(bola(h * .32, h * .32, h * .2), kulit, K), s * h * .72, h * .72, 0); if (!coret) taruh(pasang(bola(h * .19, h * .19, h * .1), campur(kulit, '#ffffff', .35), K, { kecil: 1 }), s * h * .73, h * .73, h * .15); });
  if (C.tokoh === 'kelinci') [-1, 1].forEach(s => { const e = taruh(pasang(bola(h * .2, h * .64, h * .14), kulit, K), s * h * .38, h * 1.36, -h * .05, -.08, 0, -s * .1); if (!coret) taruh(pasang(bola(h * .11, h * .46, h * .06), campur(kulit, '#ff9d9d', .5), e, { kecil: 1 }), 0, 0, h * .1); });
  if (hewan) {
    const m = pasang(bola(h * .34, h * .25, h * .24), coret || C.tokoh === 'polos' ? kulit : campur(kulit, '#ffffff', .45), K, { kecil: 1 }); taruh(m, 0, -h * .4, h * .74); if (C.tokoh === 'polos') m.visible = false;
    if (!(C.bagian || []).some(q => ['belalai', 'paruh', 'moncong'].includes(q.paket))) taruh(pasang(bola(h * .1, h * .072, h * .07), INK, K, { kecil: 1, licin: 1 }), 0, -h * .27, h * .985);
    if (C.tokoh === 'kucing') tabung([V(0, 3, -w * .6), V(4, 6, -w * .74 - 18), V(8, 26, -w * .74 - 27), V(5, 44, -w * .74 - 22)], 4.6, kulit, badan);
    else if (C.tokoh !== 'polos') { const r = C.tokoh === 'kelinci' ? 10 : 7; taruh(pasang(bola(r, r, r), C.tokoh === 'kelinci' ? '#ffffff' : kulit, badan), 0, 8, -w * .74 - r * .4); }
  } else if (kt <= .12) {
    taruh(pasang(bola(h * .1, h * .085, h * .1, null, 24, 18), kulit, K, { kecil: 1 }), 0, -h * .2, h * .95);
    if (C.rambut !== 'hijab' && C.rambut !== 'panjang') [-1, 1].forEach(s => taruh(pasang(bola(h * .13, h * .2, h * .15), kulit, K), s * h * .99, -h * .1, 0));
    const az = (x, z) => abs(atan2(x, z)); // 0 depan, PI belakang
    if (C.rambut === 'pendek' || C.rambut === 'panjang') {
      const batas = (x, z) => { const a = az(x, z); if (C.rambut === 'panjang') return .44 - .8 * halus(.5, 1.45, a) + .07 * x; return a < 1.25 ? .44 - .3 * halus(.25, 1.25, a) + .07 * x : .14 - .02 - .62 * halus(1.75, 2.5, a); };
      pasang(tempurung(batas), C.helai, K);
      if (C.rambut === 'panjang') {
        const y0 = sh - tb * .42 - hy, S = new THREE.Shape(); S.moveTo(-h * .9, h * .1); S.bezierCurveTo(-h * 1.16, -h * .6, -h * 1.1, y0 + 8, -h * .72, y0); S.quadraticCurveTo(0, y0 - 7, h * .72, y0); S.bezierCurveTo(h * 1.1, y0 + 8, h * 1.16, -h * .6, h * .9, h * .1); S.quadraticCurveTo(0, h * .6, -h * .9, h * .1);
        const g = new THREE.ExtrudeGeometry(S, { depth: h * .42, bevelThickness: h * .22, bevelSize: h * .1, bevelOffset: -h * .1, bevelSegments: lipat ? 1 : 8, curveSegments: lipat ? 3 : 24 }); if (!lipat) jahit(g); taruh(pasang(g, C.helai, K), 0, 0, -h * .7);
      }
    } else if (C.rambut === 'topi') {
      pasang(tempurung((x, z) => .22 - .06 * (1 - z), 1.07), C.helai, K);
      const g = bola(h * .72, h * .07, h * .7, null, 48, 20), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, p.getY(i) - (p.getX(i) / h) ** 2 * h * .22); g.computeVertexNormals(); jahit(g);
      taruh(pasang(g, campur(C.helai, '#000000', .12), K), 0, h * .24, h * .92, .1); taruh(pasang(bola(h * .08, h * .05, h * .08), campur(C.helai, '#000000', .12), K, { kecil: 1 }), 0, h * 1.07, 0);
    } else if (C.rambut === 'hijab') {
      pasang(bola(h, h, h * tz, (x, y, z) => { const d = hypot(x / .78, (y + .07) / .84); return z > 0 ? .88 + .24 * halus(.92, 1.1, d) : 1.12; }, 260, 200), C.helai, K);
      const L = sh - hy, q = new THREE.CatmullRomCurve3([V(h * .3, -h * .62, 0), V(h * .82, -h * .7, 0), V(max(w * .98, h * .72), L - 2, 0), V(w * 1.22, L - tb * .26, 0), V(w * 1.17, L - tb * .36, 0), V(w * .9, L - tb * .33, 0)], false, 'catmullrom', .5);
      const g = putar(q.getPoints(lipat ? 7 : 40).map(v => [v.x, v.y]).reverse(), 72), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = halus(L, L - tb * .3, p.getY(i)); p.setY(i, p.getY(i) - k * tb * .14 * max(0, p.getZ(i) / w)); } g.computeVertexNormals(); jahit(g);
      const m = pasang(g, C.helai, K); m.scale.z = .84; m.material.side = THREE.DoubleSide;
    }
  }
  // ---- wajah: digambar ulang tiap gambar
  const es = max(2.2, h * .09), W = new THREE.Group(); K.add(W);
  const tempel = (g, warna, x, y, naik = 0, o = {}) => { const m = pasang(g, warna, W, { kecil: 1, ...o }), p = muka(x, y, naik); m.position.copy(p); m.quaternion.setFromUnitVectors(V(0, 0, 1), (kt > .12 ? V((p.x / h) ** 5, (p.y / h) ** 5, 1) : p.clone().multiply(V(1, 1 / ty ** 2, 1 / tz ** 2))).normalize()); return m; };
  const garis = (P, r, warna = INK) => tabung(P.map(([x, y]) => muka(x, y, r * .25)), r, warna, W, { kecil: 1, n: 20, s: 8 });
  const busur = (x0, y0, x1, y1, ly) => [0, .25, .5, .75, 1].map(k => [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + ly * .75 * 4 * k * (1 - k) / 1]);
  // permukaan moncong hewan, tempat mulutnya
  const adaMoncong = (C.bagian || []).some(q => q.paket === 'moncong');
  const moncong = (x, y, n = 0) => C.tokoh === 'polos' ? (adaMoncong ? V(x, y, h * .82 + h * .46 * sqrt(max(0, 1 - (x / (h * .52)) ** 2 - ((y + h * .36) / (h * .36)) ** 2)) + n) : muka(x, y, n)) : V(x, y, h * .74 + h * .24 * sqrt(max(0, 1 - (x / (h * .34)) ** 2 - ((y + h * .4) / (h * .25)) ** 2)) + n);
  const mulutTitik = P => hewan ? tabung(P.map(([x, y]) => moncong(x * .85, y * .85 - h * .07, es * .05)), es * .3, INK, W, { kecil: 1, n: 20, s: 8 }) : garis(P, es * .34);
  const hatiBentuk = z => { const S = new THREE.Shape(); S.moveTo(0, -z * .8); S.bezierCurveTo(-z * 1.5, z * .3, -z * .6, z * 1.2, 0, z * .35); S.bezierCurveTo(z * .6, z * 1.2, z * 1.5, z * .3, 0, -z * .8); return new THREE.ExtrudeGeometry(S, { depth: es * .25, bevelThickness: es * .25, bevelSize: es * .2, bevelSegments: 3, curveSegments: 10 }); };
  // kacamata hitam di posisi normal menutup mata, jadi matanya tidak digambar supaya tidak mencuat dari bingkainya
  const tutup = (C.bagian || []).some(q => q.paket === 'kacamata_hitam' && [0, 1].every(i => Math.abs((q.geser || [])[i] || 0) < .12) && (q.skala == null ? 1 : q.skala) >= .75);
  function wajah(expr, t, mulut) {
    W.children.slice().forEach(m => { W.remove(m); m.geometry.dispose(); m.material.dispose(); });
    const ey = -h * .08, kaget = expr === 'shock' || expr === 'panic', kedip = (t % 3.4) > 3.28 && !kaget, besar = { shock: 1.5, panic: 1.35, love: 1.1 }[expr] || 1;
    [-1, 1].forEach(s => {
      const x = s * h * .36, g = expr === 'smug' ? es * .5 : 0;
      if (tutup) ;
      else if (expr === 'love') tempel(hatiBentuk(es * 2.5 * (1 + .12 * sin(t * 7))), '#db3854', x, ey, 0, { licin: 1 });
      else if (expr === 'sleepy' || kedip) garis(busur(x - es * 1.6, ey, x + es * 1.6, ey, -es * 1.2), es * .36);
      else if (expr === 'cry' || (C.mata === 'senyum' && (expr === 'happy' || expr === 'smug'))) garis(busur(x - es * 1.6, ey, x + es * 1.6, ey, es * 1.7), es * .36);
      else {
        if (C.mata === 'bulat' || kaget) { const r = es * 2.4 * besar * (C.mata !== 'bulat' ? .85 : 1), p = es * (kaget ? .75 : 1.15); tempel(bola(r + es * .3, r + es * .3, es * .5, null, 36, 20), INK, x, ey, -es * .15); tempel(bola(r, r, es * .7, null, 36, 20), '#ffffff', x, ey, 0, { licin: 1 }); tempel(bola(p, p, es * .4, null, 24, 14), INK, x + g, ey, es * .62, { licin: 1 }); }
        else { tempel(bola(es * 1.05, es * 1.2, es * .5, null, 28, 18), INK, x + g, ey, 0, { licin: 1 }); if (!coret && !lipat) tempel(bola(es * .3, es * .3, es * .12, null, 12, 8), '#ffffff', x + g + es * .32, ey + es * .42, es * .42, { polos: 1 }); }
        if (expr === 'smug') garis(busur(x - es * 1.9, ey + es * 1.5, x + es * 1.9, ey + es * 1.5, 0), es * .32);
      }
      const by = ey + es * 3.3, d = s > 0 ? es * .75 : -es * .6;
      if (expr === 'angry') garis(busur(x - s * es * 1.9, by - es * 1.7, x + s * es * 1.7, by + es * .2, 0), es * .42);
      else if (['sad', 'cry', 'panic'].includes(expr)) garis(busur(x - s * es * 1.7, by + es * .3, x + s * es * 1.8, by - es * 1.2, 0), es * .33);
      else if (expr === 'confused') garis(busur(x - es * 1.6, by + d, x + es * 1.6, by + d, es * .6), es * .33);
      else if (expr === 'shock') garis(busur(x - es * 1.6, by + es * 1.2, x + es * 1.6, by + es * 1.2, es * .8), es * .33);
      if (!coret && expr !== 'shock' && expr !== 'angry') tempel(bola(h * .14, h * .085, h * .02, null, 24, 12), campur(kulit, '#d95930', .38), s * h * .6, -h * .36, -h * .004);
      if (expr === 'cry') { const q = (t * 1.4 + (s > 0 ? .5 : 0)) % 1; tempel(bola(es * .8, es * 1.2, es * .6, null, 20, 14), '#55a8ee', x + s * es * .6, ey - h * (.18 + .5 * q), 0, { licin: 1 }); }
    });
    if (expr === 'panic') { const m = pasang(bola(es * .9, es * 1.4, es * .8, null, 20, 14), '#55a8ee', W, { kecil: 1, licin: 1 }); m.position.set(h * .98, h * .5, h * .35); }
    const my = -h * .5, m = h * .2, buka = mulut ? mulut[1] : kaget ? (expr === 'shock' ? .75 : .45) : 0;
    if (buka > .1) {
      const rx = m * (mulut ? mulut[0] : expr === 'shock' ? .6 : .85) * (hewan ? .8 : 1), ry = mulut ? h * .21 * buka : h * .05 + h * .15 * buka, M = new THREE.Group(), p = hewan ? moncong(0, my * .85 - h * .1 - ry * .15, 0) : muka(0, my - ry * .3);
      M.position.copy(p); M.quaternion.setFromUnitVectors(V(0, 0, 1), (hewan ? V(0, -.35, 1) : p.clone()).normalize()); W.add(M); M.geometry = { dispose() {} }; M.material = { dispose() {} };
      const bagian = (g, c, x, y, z) => { const k = new THREE.Mesh(g, bahan(coret ? 'coret' : 'datar', c)); k.position.set(x, y, z); M.add(k); };
      bagian(bola(rx, ry, es * .55, null, 32, 18), '#5c1c1a', 0, 0, 0);
      if (mulut && mulut[2] && buka > .3) bagian(new THREE.SphereGeometry(1, 28, 10, 0, 2 * PI, 0, PI * .36).scale(rx * .93, ry * .93, es * .62), '#ffffff', 0, 0, es * .02);
      if (buka > .5) bagian(bola(rx * .6, ry * .36, es * .3, null, 22, 12), '#e06661', 0, -ry * .55, es * .32);
    } else if (['sad', 'cry', 'angry'].includes(expr)) mulutTitik(busur(-m * .9, my - h * .08, m * .9, my - h * .08, h * .12));
    else if (expr === 'smug') mulutTitik(busur(-m * .4, my - h * .05, m * 1.2, my + h * .04, -h * .07));
    else if (expr === 'confused') mulutTitik([[-m, my], [-m * .5, my + h * .05], [0, my], [m * .5, my - h * .05], [m, my + h * .02]]);
    else if (expr === 'sleepy') { const b = bola(m * .32, h * .045 * (1.3 + .4 * sin(t * 2)), es * .4, null, 20, 12); if (hewan) { const k = pasang(b, '#5c1c1a', W, { kecil: 1 }); k.position.copy(moncong(0, -h * .5)); } else tempel(b, '#5c1c1a', 0, my); }
    else mulutTitik(busur(-m, my + h * .02, m, my + h * .02, -h * .14));
  }

  // ---- bagian rakitan
  const goyang = [], us = { kepala: [h, h, h, h], badan: [w, tb, w * .74, w], tangan_ki: [w, w, w, w], tangan_ka: [w, w, w, w] };
  const wadah = { kepala: K, badan: new THREE.Group(), tangan_ki: new THREE.Group(), tangan_ka: new THREE.Group() }; wadah.badan.position.y = tb / 2; badan.add(wadah.badan); badanLuar.add(wadah.tangan_ki, wadah.tangan_ka);
  uraikan(C.bagian, kulit).forEach(z => {
    const [px, py, pz, u] = us[z.di], g = bentuk(z, u, z.ht ? py / u : 1, lipat); if (!lipat && g.index) { g.computeVertexNormals(); jahit(g); } else if (!lipat) jahit(g);
    const m = pasang(g, z.w, wadah[z.di], { licin: z.b === 'kotak' && z.w === '#1b1b1f' }), r = z.r.map(v => v * PI / 180); m.position.set(z.p[0] * px, z.p[1] * py, z.p[2] * pz); m.rotation.set(...r); if (z.q) { const L = new THREE.Group(); wadah[z.di].add(L); L.position.copy(m.position); L.rotation.z = z.q; m.position.set(0, 0, 0); L.add(m); }
    if (z.b === 'lengkung') { const [q, e] = g.userData.ujung, B = pasang(new THREE.SphereGeometry(e, 16, 12), z.w, m, { kecil: 1 }); B.position.copy(q); pasang(new THREE.SphereGeometry(z.u[0] * u, 20, 14), z.w, m, { kecil: 1 }); }
    if (z.g) goyang.push([m, r[2], z.g * PI / 180 * (z.m ? -1 : 1)]);
  });

  // ---- gerakan. Tangan dan kaki dalam koordinat badan: x kanan layar, y ke atas, z ke depan
  const La = hypot(w * .14 + 14, tb * .72 - 13) * 1.03, bahuY = sh - 13;
  function gerak(aksi, t, o = {}) {
    const dm = sh - tb * .72, f = aksi === 'run' ? 13 : 7, lari = aksi === 'run', atas = hy + h * .7, q0 = sin(t * 1.6);
    const p = { ki: V(-w - 14, dm, 3), ka: V(w + 14, dm, 3), k1: V(-w * .48, 0, 0), k2: V(w * .48, 0, 0), t1: 0, t2: 0, y: 0, x: 0, rz: 0, rx: 0, ry: 0, kx: 0, ky: 0, kz: q0 * .03 };
    if (aksi === 'talk') { p.ka = V(w + 17 + 4 * sin(t * 7), sh - 6 + 7 * sin(t * 5), w * .7 + 12); p.kx = .05 * sin(t * 5); p.kz = .05 * sin(t * 3); }
    else if (aksi === 'walk' || lari) {
      const q = sin(t * f), c = cos(t * f), a = leg * (lari ? 1 : .72); p.ry = 1.38; p.rx = lari ? .17 : .04; p.y = abs(c) * (lari ? 6 : 2.5);
      p.k1 = V(-w * .36, max(0, -c) * leg * (lari ? .55 : .3), -q * a); p.k2 = V(w * .36, max(0, c) * leg * (lari ? .55 : .3), q * a); p.t1 = -max(0, -c) * .5 * (q > 0 ? 1 : -.4); p.t2 = -max(0, c) * .5 * (q < 0 ? 1 : -.4);
      const sw = tb * (lari ? .55 : .42); p.ki = V(-w - 7, dm + abs(q) * 4 + (lari ? tb * .24 : 0), q * sw + (lari ? 6 : 0)); p.ka = V(w + 7, dm + abs(q) * 4 + (lari ? tb * .24 : 0), -q * sw + (lari ? 6 : 0)); p.kx = -p.rx * .8; p.ky = -.16;
    } else if (aksi === 'jump' || aksi === 'celebrate') {
      const q = abs(sin(t * (aksi === 'jump' ? 3.4 : 5))); p.y = q * (aksi === 'jump' ? 44 : 19); p.ki = V(-w - 22, atas - 6 * sin(t * 11), 6); p.ka = V(w + 22, atas + 6 * sin(t * 11), 6); p.k1 = V(-w * .75, -q * 3, -q * 6); p.k2 = V(w * .75, -q * 3, -q * 6); p.t1 = p.t2 = q * .5; p.kx = -.12 * q;
    } else if (aksi === 'fall') { const q = min(1, t * 1.6) ** 2; p.rz = -1.42 * q; p.y = w * .75 * q; p.x = -(sh * .5) * q; p.ki = V(-w - 24, sh + 12, 8); p.ka = V(w + 26, sh + 8, 10); p.k1 = V(-w * .9, 4 * q, 6 * q); p.k2 = V(w * .9, 8 * q, 14 * q); p.ry = .25 * q; }
    else if (aksi === 'facepalm') { p.ka = V(h * .24, hy - h * .02, h * 1.12); p.kx = .16 + .02 * sin(t * 3); p.kz = .06; }
    else if (aksi === 'shrug') { const q = .5 + .5 * sin(t * 3); p.ki = V(-w - 26, sh - 4 + 6 * q, 12); p.ka = V(w + 26, sh - 4 + 6 * q, 12); p.kz = .13; p.bahu = 4 * q; }
    else if (aksi === 'point') { p.ka = V(w + 32 + 3 * sin(t * 6), sh - 4, 20); p.ry = .3; p.ky = .1; }
    else if (aksi === 'dance') { const q = sin(t * 6); p.ki = V(-w - 24, sh + (atas - sh) * (.5 + .5 * q), 10); p.ka = V(w + 24, sh + (atas - sh) * (.5 - .5 * q), 10); p.rz = -.1 * q; p.ry = .35 * q; p.y = abs(cos(t * 6)) * 6; p.kz = .13 * q; p.k1 = V(-w * .7, max(0, q) * 10, 0); }
    else if (aksi === 'shiver') { p.x = 2 * sin(t * 46); p.ki = V(w * .4, sh - tb * .42, w * .74 + 5); p.ka = V(-w * .4, sh - tb * .56, w * .74 + 6); p.kx = .1; }
    else if (aksi === 'sit' || aksi === 'type') {
      p.ry = aksi === 'type' ? .75 : .5; p.y = -leg * .28; p.duduk = 1; p.k1 = V(-w * .5, leg * .28, leg * .95); p.k2 = V(w * .5, leg * .28, leg * .95);
      if (aksi === 'type') { p.ki = V(-w * .42, sh - tb * .6 - 2 * sin(t * 17), w * .74 + 16); p.ka = V(w * .42, sh - tb * .6 - 2 * cos(t * 19), w * .74 + 16); p.kx = .14; } else { p.ki = V(-w * .7, sh - tb * .82, w * .8 + 6); p.ka = V(w * .7, sh - tb * .82, w * .8 + 6); }
    } else if (aksi === 'sleep') { p.baring = 1; p.ki = V(-w - 6, dm, 8); p.ka = V(w * .55, dm + 2, w * .78 + 5); }
    if (o.pegang && !['walk', 'run'].includes(aksi)) p.ka = V(w + 12, sh - 8 + 2 * sin(t * 3), w * .7 + 16); else if (o.pegang) p.ka = V(w + 4, sh - tb * .4, w * .7 + 20);
    if (o.papan) { const b = max(w, 27) + 20, z = w * .74 + 16; p.ki = V(-b, sh - tb * .52, z); p.ka = V(b, sh - tb * .52, z); }
    // badan
    const napas = 1 + .012 * sin(t * 2.6); badan.scale.y = napas; badan.position.y = hip; leher.rotation.set(p.kx, p.ky * (o.balik ? -1 : 1), p.kz); leher.scale.y = 1 / napas;
    // lengan: siku menekuk keluar kalau tangan dekat dengan bahu
    [[lengan[0], p.ki], [lengan[1], p.ka]].forEach(([l, H]) => {
      const B = V(l.s * w * .74, bahuY + (p.bahu || 0), 0), d = B.distanceTo(H), lk = sqrt(max(0, La * La - d * d)) * .5, M = B.clone().add(H).multiplyScalar(.5).add(V(l.s * (3 + lk * .75), -lk * .55, -2 - (H.z < w * .5 ? lk * .4 : 0)));
      const luar = h + w * .3 + 3; // jangan menembus kepala
      if (H.z > h * .6 && H.y > hy - h * .6) { M.z = h * .95; M.y = min(M.y, hy - h * .75); M.x = l.s * max(abs(M.x), w * .8); }
      else if (H.y > sh + 2 && abs(H.x) < h * 1.5) { H.x = l.s * max(abs(H.x), luar * sqrt(max(.05, 1 - min(1, abs(H.y - hy) / (h * 1.3)) ** 2))); M.x = l.s * max(abs(M.x), min(luar, w * .74 + 30)); M.y = min(M.y, max(sh + 4, H.y - 16)); }
      tekuk(l.t, [B, M, H], l.r); l.tg.position.copy(H);
    });
    [[kaki[0], p.k1, p.t1], [kaki[1], p.k2, p.t2]].forEach(([k, F, tk]) => {
      const A = V(k.s * w * .46, hip + 3, 0), P = V(F.x, F.y + 9, F.z), d = A.distanceTo(P), lk = sqrt(max(0, (leg * 1.04) ** 2 - d * d)) * .5, M = p.duduk ? V(F.x, hip - 1, F.z - 4) : A.clone().add(P).multiplyScalar(.5).add(V(0, 0, lk * .9));
      tekuk(k.t, p.duduk ? [A, V(F.x, hip, F.z * .55), M, P] : [A, M, P], k.r); k.sp.position.set(F.x, F.y + 5.6, F.z + w * .2); k.sp.rotation.x = -(tk || 0);
    });
    wadah.tangan_ki.position.copy(lengan[0].tg.position); wadah.tangan_ka.position.copy(lengan[1].tg.position); goyang.forEach(([m, r, g]) => { m.rotation.z = r + g * sin(t * 4); });
    // seluruh tubuh
    const arah = o.balik ? -1 : 1; G.rotation.set(0, 0, 0); G.position.set(p.x * arah, p.y, 0); poros.rotation.set(p.rx, 0, p.rz * 1); G.rotation.y = p.ry * arah + (o.hadap || 0);
    if (p.baring) { G.rotation.set(0, 0, 0); poros.rotation.set(0, .5, 0); G.rotation.z = PI / 2; G.position.set((hy) * .5, w * .8, 0); }
    G.updateMatrixWorld(true); return p;
  }
  // poros = bungkus dalam, supaya condong dan arah hadap tidak saling mengganggu
  const poros = new THREE.Group(); [...G.children].forEach(k => poros.add(k)); G.add(poros);
  wajah('happy', .4); gerak('idle', .4);
  G.userData = { badan, kepala: K, lengan, wajah, gerak, tinggi: hy + h, hy, sh, hip, h, w, tb, leg };
  return G;
}

// Kursi dan laptop untuk aksi duduk dan mengetik
export function kursi(leg, w) { const g = new THREE.Group(), m = c => new THREE.MeshStandardMaterial({ color: c, roughness: .7 }), y = leg * .72 - 8, t = (a, b, c, x, yy, z, k) => { const q = new THREE.Mesh(new THREE.BoxGeometry(a, b, c), m(k)); q.position.set(x, yy, z); q.castShadow = q.receiveShadow = true; g.add(q); };
  t(w * 2.3, 6, w * 2, 0, y, 2, '#ba7517'); t(w * 2.3, w * 1.7, 5, 0, y + w * .95, -w - 1, '#ba7517'); [-1, 1].forEach(a => [-1, 1].forEach(b => t(5, y, 5, a * w, y / 2, b * w * .85, '#854f0b'))); return g; }
export function laptop(w) { const g = new THREE.Group(), m = c => new THREE.MeshStandardMaterial({ color: c, roughness: .5 }), a = new THREE.Mesh(new THREE.BoxGeometry(w * 1.7, 2.4, w * 1.1), m('#888780')), b = new THREE.Mesh(new THREE.BoxGeometry(w * 1.7, w * 1.15, 2.4), m('#5f5e5a')); b.position.set(0, w * .55, w * .62); b.rotation.x = .3; a.castShadow = b.castShadow = true; g.add(a, b); return g; }
