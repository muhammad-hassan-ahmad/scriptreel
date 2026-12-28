// Music bed + sound design + voiceover mix, synthesised in plain Node (seeded, deterministic, no samples, no dependencies).
// usage: node synth.mjs <projectDir>      reads timeline.js + vo/*.wav, writes <projectDir>/mix.wav
// Structure from the timeline: intro pad -> riser -> DROP (impact) -> groove -> breakdown -> finale chords.
// Sound effects come from TL.sfx: [time, type, param] with types impact, blip, chime, whoosh, riser, click, thud, swish.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';

const proj = path.resolve(process.argv[2] || '.');
const TL = JSON.parse(readFileSync(path.join(proj, 'timeline.js'), 'utf8').replace(/^window\.TL\s*=\s*/, '').replace(/;\s*$/, ''));
const SR = 48000, DUR = TL.duration, N = Math.ceil(SR * DUR);
const BEAT = 60 / TL.bpm, BAR = BEAT * 4, DROP = TL.drop, FIN = TL.finale, BRK = TL.breakdown ?? FIN;
const CALM = TL.beat === false; // news mode: no drums and no booms under the voice, just slow chords. "beat": true in visuals.json brings the drums back

const bus = () => [new Float32Array(N), new Float32Array(N)];
const music = bus(), sfx = bus(), voice = bus(), verb = bus();
let seed = 12345; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const mtof = m => 440 * 2 ** ((m - 69) / 12);
function put(b, i, l, r) { if (i >= 0 && i < N) { b[0][i] += l; b[1][i] += r; } }
function panG(p) { return [Math.cos((p + 1) * Math.PI / 4), Math.sin((p + 1) * Math.PI / 4)]; }
function render(b, t0, dur, fn, { gain = 1, pan = 0, send = 0 } = {}) {
  const [gl, gr] = panG(pan); const s0 = Math.round(t0 * SR), n = Math.round(dur * SR);
  for (let k = 0; k < n; k++) { const v = fn(k / SR, k) * gain; const i = s0 + k; put(b, i, v * gl, v * gr); if (send) put(verb, i, v * send * gl, v * send * gr); }
}

/* ---------- instruments ---------- */
function pad(notes, t0, dur, gain, send = 0.25) {
  if (dur <= 0) return; const att = Math.min(0.8, dur * 0.4), rel = Math.min(1.0, dur * 0.5);
  notes.forEach(m => { const f = mtof(m);
    [-1, 1].forEach(side => { const det = 1 + side * 0.0035;
      render(music, t0, dur + rel, t => { const env = Math.min(1, t / att) * (t > dur ? Math.max(0, 1 - (t - dur) / rel) : 1); const ph = 2 * Math.PI * f * det * t;
        return env * (Math.sin(ph) + 0.35 * Math.sin(2 * ph) + 0.12 * Math.sin(3 * ph) + 0.05 * Math.sin(4 * ph)) / notes.length; }, { gain, pan: side * 0.45, send }); }); });
}
function pluck(m, t0, gain, pan = 0, decay = 0.22, send = 0.35) { const f = mtof(m);
  render(music, t0, decay * 5, t => { const e = Math.exp(-t / decay) * Math.min(1, t * 400); const ph = 2 * Math.PI * f * t; return e * (Math.sin(ph) + 0.3 * Math.sin(2 * ph) * Math.exp(-t * 18)); }, { gain, pan, send }); }
function kick(t0, gain, b = music) { let ph = 0;
  render(b, t0, 0.35, t => { const f = 48 + 110 * Math.exp(-t * 32); ph += 2 * Math.PI * f / SR; return Math.sin(ph) * Math.exp(-t * 9) * Math.min(1, t * 2000); }, { gain }); }
function noiseHit(b, t0, dur, gain, { lp = 0.5, hp = 0, decay = 0.05, pan = 0, send = 0 } = {}) { let l1 = 0, l2 = 0;
  render(b, t0, dur, t => { const x = rnd() * 2 - 1; l1 += lp * (x - l1); l2 += hp * (l1 - l2); return (l1 - (hp ? l2 : 0)) * Math.exp(-t / decay); }, { gain, pan, send }); }
const clap = (t0, g) => { for (let k = 0; k < 3; k++) noiseHit(music, t0 + k * 0.011, 0.25, g, { lp: 0.35, hp: 0.08, decay: 0.07, send: 0.3 }); };
const hat = (t0, g, pan = 0.2) => noiseHit(music, t0, 0.06, g, { lp: 0.95, hp: 0.6, decay: 0.014, pan });
function bass(m, t0, dur, gain) { const f = mtof(m);
  render(music, t0, dur, t => { const e = Math.min(1, t * 300) * Math.min(1, (dur - t) * 60); const ph = 2 * Math.PI * f * t; return e * (Math.sin(ph) + 0.25 * Math.sin(2 * ph)); }, { gain }); }

/* ---------- sound design ---------- */
function impact(t0, size = 1) { if (CALM) return; let ph = 0;
  render(sfx, t0, 2.2 * size, t => { const f = 32 + 70 * Math.exp(-t * 9); ph += 2 * Math.PI * f / SR; return Math.sin(ph) * Math.exp(-t * 2.4 / size); }, { gain: 0.55 * size });
  noiseHit(sfx, t0, 1.6, 0.35 * size, { lp: 0.12, decay: 0.25 * size, send: 0.9 }); noiseHit(sfx, t0, 0.3, 0.18 * size, { lp: 0.9, hp: 0.3, decay: 0.03 }); }
function riser(t0, t1, gain) { let l = 0, ph = 0; const d = t1 - t0; if (d <= 0) return;
  render(sfx, t0, d, t => { const p = t / d; const x = rnd() * 2 - 1; const c = 0.02 + 0.5 * p * p; l += c * (x - l); const f = 300 + 1400 * p * p; ph += 2 * Math.PI * f / SR; return (l * 0.9 + 0.12 * Math.sin(ph) * p) * p * p; }, { gain, send: 0.4 }); }
function whoosh(tc, gain = 0.2, pan = 0) { let l = 0, l2 = 0; const d = 0.7;
  render(sfx, tc - 0.45, d, t => { const p = t / d; const env = Math.sin(Math.PI * Math.min(1, p * 1.25)) ** 2; const c = 0.03 + 0.35 * Math.sin(Math.PI * p); const x = rnd() * 2 - 1; l += c * (x - l); l2 += 0.02 * (l - l2); return (l - l2) * env; }, { gain, pan, send: 0.3 }); }
const blip = (t0, f = 1500, gain = 0.08, pan = 0) => render(sfx, t0, 0.12, t => Math.sin(2 * Math.PI * f * t) * Math.exp(-t * 45) * Math.min(1, t * 3000), { gain, pan, send: 0.2 });
const chime = (t0, gain = 0.06) => [84, 88, 91, 96].forEach((m, i) => pluck(m, t0 + i * 0.06, gain, (i - 1.5) * 0.4, 0.6, 0.6));
function swish(t0, gain = 0.2) { let l = 0; render(sfx, t0 - 0.12, 0.25, t => { const x = rnd() * 2 - 1; l += 0.6 * (x - l); return (x - l) * Math.sin(Math.PI * t / 0.25) ** 2; }, { gain, send: 0.2 }); }
const click = t0 => { noiseHit(sfx, t0, 0.05, 0.25, { lp: 0.9, hp: 0.4, decay: 0.008 }); blip(t0 + 0.04, 660, 0.08); blip(t0 + 0.1, 990, 0.07); };
const thud = t0 => { if (CALM) return blip(t0, 880, 0.05); kick(t0, 0.25, sfx); noiseHit(sfx, t0 + 0.02, 0.04, 0.16, { lp: 0.9, hp: 0.5, decay: 0.006 }); };

/* ---------- arrangement (A minor: Am F C G) ---------- */
const PROG = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], ROOT = [45, 41, 48, 43];
const kickTimes = [];
pad([45, 52, 57, 60], 0, DROP - 0.25, 0.10, 0.4);
const hat0 = Math.min(TL.slams?.[0] ?? 1.5, DROP - 1);
if (!CALM) for (let t = hat0; t < DROP - 0.3; t += BEAT / 2) hat(t, 0.025 + 0.02 * ((t - hat0) / Math.max(0.1, DROP - hat0)));
if (!CALM) riser(Math.max(0, DROP - 2.2), DROP - 0.05, 0.2); pad([69, 72, 76], DROP - 1.2, 1.15, 0.06, 0.2);
if (DROP > 0.5) impact(DROP, 1.25);
for (let bar = 0, t = DROP; t < BRK - 0.01; bar++, t += BAR) {
  const ch = PROG[bar % 4], rt = ROOT[bar % 4]; pad(ch.map(m => m + 12), t, Math.min(BAR, BRK - t), 0.055, 0.3);
  if (CALM) { bass(rt, t, Math.min(BAR, BRK - t) * 0.95, 0.05); for (const b of [0, 2]) if (t + b * BEAT < BRK - 0.5) pluck(ch[(bar + b) % 3] + 24, t + b * BEAT, 0.022, b ? 0.35 : -0.35, 0.5, 0.6); continue; }
  for (let b = 0; b < 4; b++) { const tb = t + b * BEAT; if (tb >= BRK - 0.01) break;
    kick(tb, 0.30); kickTimes.push(tb); if (bar >= 1 && (b === 1 || b === 3)) clap(tb, 0.10);
    hat(tb + BEAT / 2, 0.035, b % 2 ? -0.3 : 0.3); bass(rt, tb, BEAT * 0.45, 0.10); bass(rt, tb + BEAT / 2, BEAT * 0.4, 0.08);
    if (bar >= 3) { const arp = [ch[0] + 24, ch[1] + 24, ch[2] + 24, ch[1] + 24]; pluck(arp[b], tb, 0.045, -0.4); pluck(arp[(b + 2) % 4], tb + BEAT / 2, 0.035, 0.4); } }
}
if (FIN > BRK + 0.5) { riser(BRK - BAR * 1.2, BRK, 0.14); pad([57, 60, 64, 69], BRK, FIN - BRK, 0.07, 0.5); riser(FIN - 1.5, FIN - 0.05, 0.12); }
impact(FIN, 1.1);
const finChords = [[53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67], [57, 60, 64, 69]];
for (let k = 0; k < 4; k++) { const t = FIN + k * BAR; if (t > DUR - 0.5) break; pad(finChords[k].map(m => m + 12), t, Math.min(BAR, DUR - t), 0.07, 0.5); bass(finChords[k][0] - 12, t, Math.min(BAR, DUR - t) * 0.9, 0.07); }
if (!CALM) for (let t = FIN; t < DUR - 1.2; t += BEAT * 2) { kick(t, 0.2); kickTimes.push(t); }
for (let k = 0; k < 24; k++) { const t = FIN + 0.1 + k * BEAT / 2; if (t > DUR - 0.5) break; pluck([81, 84, 88, 91, 93, 88][k % 6], t, 0.03 * (1 - k / 30), (k % 2 ? -1 : 1) * 0.5, 0.35, 0.6); }
Object.values(TL.scenes).slice(2).forEach(([a], i) => { if (Math.abs(a - FIN) > 0.05) whoosh(a, CALM ? 0.05 : 0.15, i % 2 ? 0.3 : -0.3); });
whoosh(DROP - 0.05, CALM ? 0.06 : 0.22);

/* ---------- storyboard sfx ---------- */
for (const [t, kind, p] of TL.sfx || []) {
  if (kind === 'impact') impact(t, p ?? 0.5); else if (kind === 'blip') blip(t, p ?? 1500, 0.07); else if (kind === 'chime') chime(t, p ?? 0.05);
  else if (kind === 'whoosh') whoosh(t, p ?? 0.18); else if (kind === 'riser') riser(t, t + (p ?? 1), 0.1); else if (kind === 'click') click(t);
  else if (kind === 'thud') thud(t); else if (kind === 'swish') swish(t, (p ?? 0.2) * (CALM ? 0.45 : 1)); else console.warn('unknown sfx type', kind);
}

/* ---------- voice ---------- */
function readWav(file) {
  const b = readFileSync(file); let p = 12, fmt, data;
  while (p < b.length - 8) { const id = b.toString('ascii', p, p + 4), sz = b.readUInt32LE(p + 4);
    if (id === 'fmt ') fmt = { tag: b.readUInt16LE(p + 8), ch: b.readUInt16LE(p + 10), sr: b.readUInt32LE(p + 12), bits: b.readUInt16LE(p + 22) };
    if (id === 'data') { data = b.subarray(p + 8, (sz === 0 || p + 8 + sz > b.length) ? b.length : p + 8 + sz); break; } p += 8 + sz + (sz & 1); }
  const n = data.length / (fmt.bits / 8) / fmt.ch, out = new Float32Array(n);
  for (let i = 0; i < n; i++) { const o = i * fmt.ch * fmt.bits / 8; out[i] = fmt.bits === 32 && fmt.tag === 3 ? data.readFloatLE(o) : fmt.bits === 16 ? data.readInt16LE(o) / 32768 : data.readInt32LE(o) / 2147483648; }
  if (fmt.sr !== SR) throw new Error(`${file}: sample rate ${fmt.sr}, expected ${SR}`);
  return out;
}
let vpk = 1e-9; const lines = (TL.voice || []).map(([k, t]) => { const f = path.join(proj, 'vo', k + '.wav'); if (!existsSync(f)) { console.warn('missing voice', f); return null; }
  const d = readWav(f); for (const v of d) vpk = Math.max(vpk, Math.abs(v)); return [d, t]; }).filter(Boolean);
for (const [d, t] of lines) { const s0 = Math.round(t * SR); for (let k = 0; k < d.length; k++) { const v = d[k] / vpk * 0.8; put(voice, s0 + k, v, v); put(verb, s0 + k, v * 0.05, v * 0.05); } }

/* ---------- reverb + mix ---------- */
function reverb(inp, combs, aps) { const out = new Float32Array(N);
  for (const [len, fb] of combs) { const buf = new Float32Array(len); let i = 0, lp = 0; for (let n = 0; n < N; n++) { const y = buf[i]; lp = y * 0.7 + lp * 0.3; buf[i] = inp[n] + lp * fb; out[n] += y / combs.length; i = (i + 1) % len; } }
  for (const len of aps) { const buf = new Float32Array(len); let i = 0; for (let n = 0; n < N; n++) { const b = buf[i], x = out[n]; buf[i] = x + b * 0.5; out[n] = -x + b; i = (i + 1) % len; } }
  return out; }
const rvL = reverb(verb[0], [[1557, .84], [1617, .84], [1491, .84], [1422, .84]], [225, 556]);
const rvR = reverb(verb[1], [[1580, .84], [1640, .84], [1514, .84], [1445, .84]], [248, 579]);
const sc = new Float32Array(N).fill(1);
for (const t of kickTimes) { const s0 = Math.round(t * SR); for (let k = 0; k < SR * 0.3 && s0 + k < N; k++) sc[s0 + k] = Math.min(sc[s0 + k], 1 - 0.35 * Math.exp(-k / SR * 12)); }
const MUS = (CALM ? 0.7 : 0.85) * (TL.music ?? 1); // TL.music: music level, 1 = promo film
let env = 0; const atk = 1 - Math.exp(-1 / (SR * 0.015)), rel = 1 - Math.exp(-1 / (SR * 0.4));
const outL = new Float32Array(N), outR = new Float32Array(N); let pk = 1e-9;
for (let n = 0; n < N; n++) {
  const a = Math.abs(voice[0][n]); env += (a - env) * (a > env ? atk : rel); const duck = 1 - 0.5 * Math.min(1, env * 6);
  const fo = Math.min(1, Math.max(0, (DUR - 0.15 - n / SR) / 1.6));
  const mL = (music[0][n] * sc[n] * MUS + sfx[0][n] * 0.8 + rvL[n] * 0.9) * duck, mR = (music[1][n] * sc[n] * MUS + sfx[1][n] * 0.8 + rvR[n] * 0.9) * duck;
  outL[n] = Math.tanh((mL + voice[0][n]) * 1.05) * fo; outR[n] = Math.tanh((mR + voice[1][n]) * 1.05) * fo; pk = Math.max(pk, Math.abs(outL[n]), Math.abs(outR[n]));
}
const g = 0.89 / pk, wav = Buffer.alloc(44 + N * 4);
wav.write('RIFF', 0); wav.writeUInt32LE(36 + N * 4, 4); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(2, 22);
wav.writeUInt32LE(SR, 24); wav.writeUInt32LE(SR * 4, 28); wav.writeUInt16LE(4, 32); wav.writeUInt16LE(16, 34); wav.write('data', 36); wav.writeUInt32LE(N * 4, 40);
for (let n = 0; n < N; n++) { wav.writeInt16LE(Math.round(Math.max(-1, Math.min(1, outL[n] * g)) * 32767), 44 + n * 4); wav.writeInt16LE(Math.round(Math.max(-1, Math.min(1, outR[n] * g)) * 32767), 46 + n * 4); }
writeFileSync(path.join(proj, 'mix.wav'), wav);
const rms = (b, a, z) => { let s = 0, c = 0; for (let n = Math.round(a * SR); n < Math.min(N, Math.round(z * SR)); n += 4) { s += b[n] * b[n]; c++; } return 10 * Math.log10(s / Math.max(1, c) + 1e-12); };
const [k1, t1] = TL.voice?.[1] || TL.voice?.[0] || ['', 0];
const vdb = rms(voice[0], t1, t1 + 2.5), mdb = rms(music[0], t1, t1 + 2.5);
console.log(`mix.wav ${DUR}s | voice ${vdb.toFixed(1)} dB vs music ${mdb.toFixed(1)} dB (pre-duck) on ${k1}`);
if (lines.length && vdb < -60) { console.error('voice bus is silent: check vo/*.wav'); process.exit(1); }
