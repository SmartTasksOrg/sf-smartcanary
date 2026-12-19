// SmartCanary rigidity scoring -- native Node.js port (dependency-free).
// Mirrors src/sf_smartcanary/scoring.py exactly. The spec is the contract: this loads the same constants and
// must produce the same report as the Python reference for every conformance vector.
'use strict';

const SPEC_VERSION = "1.2.0";
const KINK_SCALE = 0.12;
const B1_SCALE = 0.8;
const SPIKE_FLOOR = 150.0;
const FLAG_THRESHOLD = 1.0;
const EPS = 1e-9;

function linfit(xs, ys) {
  const n = xs.length;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let sxx = 0, sxy = 0;
  for (let i = 0; i < n; i++) { sxx += (xs[i] - mx) ** 2; sxy += (xs[i] - mx) * (ys[i] - my); }
  const slope = sxx > 0 ? sxy / sxx : 0.0;
  return [slope, my - slope * mx];
}

function median(vals) {
  if (!vals.length) return 0.0;
  const s = [...vals].sort((a, b) => a - b);
  const n = s.length;
  return n % 2 ? s[(n - 1) / 2] : 0.5 * (s[n / 2 - 1] + s[n / 2]);
}

function spacingRatio(vals) {
  const s = [...vals].sort((a, b) => a - b);
  const gaps = [];
  for (let i = 1; i < s.length; i++) { const g = s[i] - s[i - 1]; if (g > 1e-12) gaps.push(g); }
  if (gaps.length < 3) return null;
  let sum = 0, cnt = 0;
  for (let i = 1; i < gaps.length; i++) { sum += Math.min(gaps[i - 1], gaps[i]) / Math.max(gaps[i - 1], gaps[i]); cnt++; }
  return sum / cnt;
}

const r6 = (x) => Math.round(x * 1e6) / 1e6;

function scoreFromMeasurements(profile, eigenvalues) {
  const n = profile.length;
  const xs = Array.from({ length: n }, (_, i) => i);

  const [slope, intercept] = linfit(xs, profile);
  const resid = profile.map((p, i) => p - (slope * i + intercept));
  const drop = Math.max(Math.abs(profile[0] - profile[n - 1]), EPS);
  const kink = Math.max(...resid.map(Math.abs)) / drop;

  const [slope2, intercept2] = linfit(xs.slice(1), profile.slice(1));
  const b1_out = (intercept2 - profile[0]) / drop;

  const lam = eigenvalues.filter((e) => e > EPS);
  const med = lam.length ? median(lam) : 1.0;
  const spike = (lam.length && med > 0) ? lam[lam.length - 1] / med : NaN;
  const rStat = lam.length ? spacingRatio(lam.map((e) => Math.log(e))) : null;

  const spikeTerm = (Number.isFinite(spike) && spike > SPIKE_FLOOR) ? spike / SPIKE_FLOOR : 0.0;
  const weakness = Math.max(b1_out / B1_SCALE, kink / KINK_SCALE);
  const flagged = weakness >= FLAG_THRESHOLD;

  const signals = [];
  if (b1_out / B1_SCALE >= 1.0) signals.push('short vector sticks out of the profile (uSVP gap / planted secret)');
  if (kink / KINK_SCALE >= 1.0) signals.push('profile kink (fatigue-style structure)');
  if (Number.isFinite(spike) && spike > SPIKE_FLOOR) signals.push(`spectral spike (outlier eigenvalue ${spike.toFixed(0)}x the bulk)`);
  if (!signals.length) signals.push('none: profile straight, spectrum rigid');

  const verdict = flagged ? 'WEAK: exploitable structure detected'
    : 'rigid/null: no exploitable structure found (not a proof of security)';

  return {
    spec_version: SPEC_VERSION, dim: n, kink: r6(kink), b1_out: r6(b1_out),
    spike: Number.isFinite(spike) ? r6(spike) : null,
    r_stat: rStat === null ? null : r6(rStat),
    weakness: r6(weakness), flagged, signals, verdict,
  };
}

module.exports = { scoreFromMeasurements, SPEC_VERSION, FLAG_THRESHOLD };
