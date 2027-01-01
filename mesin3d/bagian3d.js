// Bentuk dasar yang sama dengan bagian.py, dalam 3D sungguhan.
import * as THREE from 'three';
const { sin, cos, PI, max, min, hypot, abs } = Math, D = PI / 180;
export const { PAKET, uraikan } = globalThis.Bagian; // bagian.js dimuat lebih dulu
// geometri: titik pangkal dan ukuran sama dengan versi 2D
export function bentuk(z, us, ty, lipat) {
  let [a, b, c] = z.u.map(v => v * us); b *= ty; const n = v => lipat ? max(5, Math.round(v / 4)) : v, L = (P, s = 40) => new THREE.LatheGeometry(P.map(q => new THREE.Vector2(...q)), n(s));
  const pipih = g => g.scale(1, 1, c / a);
  switch (z.b) {
    case 'bola': return new THREE.SphereGeometry(1, n(40), n(28)).scale(a, b, c);
    case 'kotak': { const q = min(a, b) * (z.bulat ?? .2), S = new THREE.Shape(), t = min(c * .45, q || .5); S.moveTo(-a + q, -b); S.lineTo(a - q, -b); S.quadraticCurveTo(a, -b, a, -b + q); S.lineTo(a, b - q); S.quadraticCurveTo(a, b, a - q, b); S.lineTo(-a + q, b); S.quadraticCurveTo(-a, b, -a, b - q); S.lineTo(-a, -b + q); S.quadraticCurveTo(-a, -b, -a + q, -b);
      return new THREE.ExtrudeGeometry(S, { depth: 2 * (c - t), bevelThickness: t, bevelSize: t * .8, bevelOffset: -t * .8, bevelSegments: lipat ? 1 : 5, curveSegments: lipat ? 2 : 10 }).translate(0, 0, -(c - t)); }
    case 'kerucut': return pipih(L([[0, 0], [a * .96, 0], [a, b * .03], [a * .97, b * .07], [a * .1, b * .95], [a * .05, b * .995], [0, b]]));
    case 'silinder': { const e = min(b * .3, a * .08); return pipih(L([[0, 0], [a - e, 0], [a - e * .3, e * .3], [a, e], [a, b - e], [a - e * .3, b - e * .3], [a - e, b], [0, b]])); }
    case 'pil': { const P = []; for (let i = 0; i <= 8; i++) P.push([a * sin(i / 16 * PI), -a * cos(i / 16 * PI)]); for (let i = 8; i <= 16; i++) P.push([a * sin(i / 16 * PI), b - a * cos(i / 16 * PI)]); return pipih(L(P, 24)); }
    case 'daun': { const g = new THREE.SphereGeometry(1, n(28), lipat ? 6 : 26), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), t = (1 - Math.acos(max(-1, min(1, y))) / PI), r = hypot(p.getX(i), p.getZ(i)) || 1, w = t <= 0 || t >= 1 ? 0 : sin(PI * t ** .8) ** .8; p.setXYZ(i, p.getX(i) / r * w * a, t * b, p.getZ(i) / r * w * c * .6); } return g; }
    case 'cincin': return new THREE.TorusGeometry(1, max(c, .6) / a, lipat ? 5 : 14, lipat ? 14 : 56).scale(a, b, a);
    case 'bintang': case 'hati': { const S = new THREE.Shape(), P = z.b === 'bintang' ? [...Array(10)].map((_, i) => [(i % 2 ? .46 : 1) * a * sin(i * PI / 5), (i % 2 ? .46 : 1) * b * cos(i * PI / 5)]) : [...Array(28)].map((_, i) => { const t = i * PI / 14; return [a * sin(t) ** 3, b * .0625 * (13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)) + b * .1]; });
      P.forEach((q, i) => i ? S.lineTo(...q) : S.moveTo(...q)); const t = c * .6; return new THREE.ExtrudeGeometry(S, { depth: 2 * (c - t), bevelThickness: t, bevelSize: t * .5, bevelOffset: -t * .5, bevelSegments: lipat ? 1 : 4 }).translate(0, 0, -(c - t)); }
    case 'lengkung': { const d = z.d || 0, dz = z.dz || 0, N = lipat ? 6 : 28, P = [...Array(15)].map((_, i) => { const t = i / 14; return new THREE.Vector3(d * b * t * t, b * t * (1 - .18 * (abs(d) + abs(dz)) * t), dz * b * t * t); }), R = lipat ? 6 : 20, C = new THREE.CatmullRomCurve3(P), g = new THREE.TubeGeometry(C, N, 1, R), p = g.attributes.position, t0 = z.t ?? .3, o = new THREE.Vector3();
      for (let i = 0; i <= N; i++) { C.getPointAt(i / N, o); const q = a * (1 - (1 - t0) * i / N); for (let j = 0; j <= R; j++) { const k = i * (R + 1) + j; p.setXYZ(k, o.x + (p.getX(k) - o.x) * q, o.y + (p.getY(k) - o.y) * q, o.z + (p.getZ(k) - o.z) * q); } } g.userData.ujung = [P[14], a * t0]; return g; }
  }
}
// Corak baju: digambar ke tekstur lalu dibungkuskan ke badan
export function corak(j, dasar, w, banding = 3) { // banding = keliling badan / tinggi badan
  const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const x = c.getContext('2d'); x.fillStyle = dasar; x.fillRect(0, 0, 1024, 256); x.fillStyle = w; const d = 256 / 9, kol = max(6, Math.round(banding * 5)), gr = max(8, Math.round(banding * 4) * 2);
  if (j === 'garis' || j === 'kotak') for (let i = 0; i < 9; i += 2) x.fillRect(0, (i + .4) * d, 1024, d * (j === 'garis' ? 1 : .55));
  if (j === 'belang' || j === 'kotak') for (let i = 0; i < gr; i += 2) x.fillRect(i * 1024 / gr, 0, 1024 / gr * (j === 'belang' ? 1 : .55), 256);
  if (j === 'bintik') for (let r = 0; r < 7; r++) for (let i = 0; i <= kol; i++) { x.beginPath(); x.ellipse((i + (r % 2 ? .5 : 0)) * 1024 / kol, (r + .5) * 256 / 7, 10.5 * 4 / banding, 10.5, 0, 0, 7); x.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; return t;
}
