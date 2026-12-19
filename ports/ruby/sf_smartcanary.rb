# SmartCanary rigidity scoring -- Ruby port. Mirrors src/sf_smartcanary/scoring.py.
# Run conformance: ruby sf_smartcanary.rb ../../spec/conformance-vectors.txt
KINK_SCALE = 0.12
B1_SCALE = 0.8
SPIKE_FLOOR = 150.0
FLAG_THRESHOLD = 1.0
EPS = 1e-9

def linfit(xs, ys)
  n = xs.size
  mx = xs.sum.to_f / n
  my = ys.sum.to_f / n
  sxx = 0.0; sxy = 0.0
  n.times { |i| sxx += (xs[i]-mx)**2; sxy += (xs[i]-mx)*(ys[i]-my) }
  slope = sxx > 0 ? sxy/sxx : 0.0
  [slope, my - slope*mx]
end

def median_(v)
  s = v.sort; n = s.size
  return 0.0 if n.zero?
  n.odd? ? s[n/2] : 0.5*(s[n/2 - 1] + s[n/2])
end

def spacing_ratio(vals)
  s = vals.sort
  gaps = []
  (1...s.size).each { |i| g = s[i]-s[i-1]; gaps << g if g > 1e-12 }
  return nil if gaps.size < 3
  sum = 0.0; cnt = 0
  (1...gaps.size).each { |i| sum += [gaps[i-1],gaps[i]].min / [gaps[i-1],gaps[i]].max; cnt += 1 }
  sum / cnt
end

def score(profile, eig)
  n = profile.size; xs = (0...n).to_a
  slope, icept = linfit(xs, profile)
  maxr = 0.0; n.times { |i| r = (profile[i]-(slope*i+icept)).abs; maxr = r if r > maxr }
  drop = [(profile[0]-profile[-1]).abs, EPS].max
  kink = maxr / drop
  slope2, icept2 = linfit(xs[1..], profile[1..])
  b1 = (icept2 - profile[0]) / drop
  lam = eig.select { |e| e > EPS }
  med = lam.empty? ? 1.0 : median_(lam)
  spike = (!lam.empty? && med > 0) ? lam[-1]/med : Float::NAN
  r = lam.empty? ? nil : spacing_ratio(lam.map { |e| Math.log(e) })
  spiketerm = (spike.finite? && spike > SPIKE_FLOOR) ? spike/SPIKE_FLOOR : 0.0
  weak = [b1/B1_SCALE, kink/KINK_SCALE].max
  { kink: kink, b1_out: b1, spike: spike.finite? ? spike : nil, r_stat: r,
    weakness: weak, flagged: weak >= FLAG_THRESHOLD }
end

# ---- conformance runner ----
def close_(a, b)
  return a == b if a.nil? || b.nil?
  (a - b).abs <= 1e-6
end

path = ARGV[0] || File.join(__dir__, '..', '..', 'spec', 'conformance-vectors.txt')
ok = 0; fail = 0
File.read(path).strip.split(/\n\s*\n/).each do |blk|
  f = {}
  blk.strip.split("\n").each { |line| k, v = line.strip.split(' ', 2); f[k] = v }
  next unless f['PROFILE']
  prof = f['PROFILE'].split.map(&:to_f)
  eig = f['EIG'].split.map(&:to_f)
  got = score(prof, eig)
  exp = { kink: f['KINK'].to_f, b1_out: f['B1OUT'].to_f,
          spike: f['SPIKE'] == 'null' ? nil : f['SPIKE'].to_f,
          r_stat: f['R'] == 'null' ? nil : f['R'].to_f,
          weakness: f['WEAKNESS'].to_f, flagged: f['FLAGGED'] == '1' }
  okr = close_(got[:kink], exp[:kink]) && close_(got[:b1_out], exp[:b1_out]) &&
        close_(got[:spike], exp[:spike]) && close_(got[:r_stat], exp[:r_stat]) &&
        close_(got[:weakness], exp[:weakness]) && got[:flagged] == exp[:flagged]
  name = f['NAME'] || '?'
  if okr
    ok += 1; printf("  %-20s OK  (weakness %.6f, %s)\n", name, got[:weakness], got[:flagged] ? 'FLAG' : 'pass')
  else
    fail += 1; printf("  %-20s MISMATCH\n", name)
  end
end
printf("\nruby: %d conformant, %d mismatched\n", ok, fail)
exit(fail.zero? ? 0 : 1)
