// Combine PNGs into a grid (no deps) for quick visual review.
import fs from 'node:fs';
import zlib from 'node:zlib';
const files = process.argv.slice(3);
const outFile = process.argv[2];
function readPng(path) {
  const data = fs.readFileSync(path);
  let pos = 8, w = 0, h = 0, idat = [];
  while (pos < data.length) {
    const len = data.readUInt32BE(pos);
    const type = data.toString('ascii', pos + 4, pos + 8);
    const chunk = data.subarray(pos + 8, pos + 8 + len);
    pos += 12 + len;
    if (type === 'IHDR') { w = chunk.readUInt32BE(0); h = chunk.readUInt32BE(4); }
    else if (type === 'IDAT') idat.push(chunk);
  }
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * 3;
  const img = Buffer.alloc(w * h * 3);
  let prev = Buffer.alloc(stride);
  let p = 0;
  for (let y = 0; y < h; y++) {
    const f = raw[p++];
    const line = Buffer.from(raw.subarray(p, p + stride));
    p += stride;
    if (f === 1) for (let i = 3; i < stride; i++) line[i] = (line[i] + line[i - 3]) & 255;
    else if (f === 2) for (let i = 0; i < stride; i++) line[i] = (line[i] + prev[i]) & 255;
    else if (f === 3) for (let i = 0; i < stride; i++) {
      const a = i >= 3 ? line[i - 3] : 0;
      line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255;
    } else if (f === 4) for (let i = 0; i < stride; i++) {
      const a = i >= 3 ? line[i - 3] : 0;
      const b = prev[i];
      const c = i >= 3 ? prev[i - 3] : 0;
      const pp = a + b - c, pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c);
      const pr = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
      line[i] = (line[i] + pr) & 255;
    }
    line.copy(img, y * stride);
    prev = line;
  }
  return { w, h, img };
}
const imgs = files.map(readPng);
const w = Math.max(...imgs.map((i) => i.w));
const h = Math.max(...imgs.map((i) => i.h));
const cols = Math.ceil(Math.sqrt(imgs.length));
const rows = Math.ceil(imgs.length / cols);
const W = w * cols, H = h * rows;
const out = Buffer.alloc(W * H * 3, 12);
imgs.forEach((im, i) => {
  const ox = (i % cols) * w, oy = Math.floor(i / cols) * h;
  for (let y = 0; y < im.h; y++) im.img.copy(out, ((oy + y) * W + ox) * 3, y * im.w * 3, (y + 1) * im.w * 3);
});
const raw = Buffer.alloc((W * 3 + 1) * H);
for (let y = 0; y < H; y++) out.copy(raw, y * (W * 3 + 1) + 1, y * W * 3, (y + 1) * W * 3);
const table = new Uint32Array(256);
for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; table[n] = c >>> 0; }
const crc32 = (buf) => { let c = 0xffffffff; for (const b of buf) c = table[(c ^ b) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (type, data) => {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const t = Buffer.from(type, 'ascii');
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(Buffer.concat([t, data])));
  return Buffer.concat([len, t, data, crc]);
};
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 2;
fs.writeFileSync(outFile, Buffer.concat([
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
  chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0)),
]));
console.log('wrote', outFile, W, H);
