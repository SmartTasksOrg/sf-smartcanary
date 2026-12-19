// SmartCanary rigidity scoring -- Rust port (no external crates). Mirrors src/sf_smartcanary/scoring.py.
// Build & run: rustc -O main.rs -o sf_smartcanary && ./sf_smartcanary ../../spec/conformance-vectors.txt
//   or via cargo: cargo run --release -- ../../spec/conformance-vectors.txt
use std::env;
use std::fs;
use std::process::exit;

const KINK_SCALE: f64 = 0.12;
const B1_SCALE: f64 = 0.8;
const SPIKE_FLOOR: f64 = 150.0;
const FLAG_THRESHOLD: f64 = 1.0;
const EPS: f64 = 1e-9;

fn linfit(xs: &[f64], ys: &[f64]) -> (f64, f64) {
    let n = xs.len() as f64;
    let (mx, my) = (xs.iter().sum::<f64>() / n, ys.iter().sum::<f64>() / n);
    let mut sxx = 0.0;
    let mut sxy = 0.0;
    for i in 0..xs.len() {
        sxx += (xs[i] - mx) * (xs[i] - mx);
        sxy += (xs[i] - mx) * (ys[i] - my);
    }
    let slope = if sxx > 0.0 { sxy / sxx } else { 0.0 };
    (slope, my - slope * mx)
}

fn median(v: &[f64]) -> f64 {
    if v.is_empty() {
        return 0.0;
    }
    let mut s = v.to_vec();
    s.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = s.len();
    if n % 2 == 1 { s[n / 2] } else { 0.5 * (s[n / 2 - 1] + s[n / 2]) }
}

fn spacing_ratio(v: &[f64]) -> Option<f64> {
    let mut s = v.to_vec();
    s.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mut gaps = Vec::new();
    for i in 1..s.len() {
        let g = s[i] - s[i - 1];
        if g > 1e-12 {
            gaps.push(g);
        }
    }
    if gaps.len() < 3 {
        return None;
    }
    let mut sum = 0.0;
    let mut cnt = 0;
    for i in 1..gaps.len() {
        sum += gaps[i - 1].min(gaps[i]) / gaps[i - 1].max(gaps[i]);
        cnt += 1;
    }
    Some(sum / cnt as f64)
}

struct Report {
    kink: f64,
    b1: f64,
    weakness: f64,
    spike: Option<f64>,
    r: Option<f64>,
    flagged: bool,
}

fn score(profile: &[f64], eig: &[f64]) -> Report {
    let n = profile.len();
    let xs: Vec<f64> = (0..n).map(|i| i as f64).collect();
    let (slope, icept) = linfit(&xs, profile);
    let mut maxr = 0.0_f64;
    for i in 0..n {
        maxr = maxr.max((profile[i] - (slope * i as f64 + icept)).abs());
    }
    let drop = (profile[0] - profile[n - 1]).abs().max(EPS);
    let kink = maxr / drop;
    let (slope2, icept2) = linfit(&xs[1..], &profile[1..]);
    let b1 = (icept2 - profile[0]) / drop;

    let lam: Vec<f64> = eig.iter().cloned().filter(|&e| e > EPS).collect();
    let med = if lam.is_empty() { 1.0 } else { median(&lam) };
    let mut spike = None;
    let mut r = None;
    let mut spike_term = 0.0;
    if !lam.is_empty() && med > 0.0 {
        let sp = lam[lam.len() - 1] / med;
        spike = Some(sp);
        if sp > SPIKE_FLOOR {
            spike_term = sp / SPIKE_FLOOR;
        }
        let logs: Vec<f64> = lam.iter().map(|&e| e.ln()).collect();
        r = spacing_ratio(&logs);
    }
    let weak = (b1 / B1_SCALE).max(kink / KINK_SCALE);
    Report { kink, b1, weakness: weak, spike, r, flagged: weak >= FLAG_THRESHOLD }
}

fn close_opt(a: Option<f64>, b: Option<f64>) -> bool {
    match (a, b) {
        (Some(x), Some(y)) => (x - y).abs() <= 1e-6,
        (None, None) => true,
        _ => false,
    }
}

fn parse_floats(s: &str) -> Vec<f64> {
    s.split_whitespace().filter_map(|t| t.parse::<f64>().ok()).collect()
}

fn main() {
    let path = env::args().nth(1).unwrap_or_else(|| "../../spec/conformance-vectors.txt".to_string());
    let data = fs::read_to_string(&path).unwrap_or_else(|_| {
        eprintln!("cannot read {}", path);
        exit(2);
    });
    let (mut ok, mut fail) = (0, 0);
    for blk in data.trim().split("\n\n") {
        let mut f = std::collections::HashMap::new();
        for line in blk.lines() {
            if let Some(sp) = line.find(' ') {
                f.insert(line[..sp].to_string(), line[sp + 1..].to_string());
            }
        }
        if !f.contains_key("PROFILE") {
            continue;
        }
        let prof = parse_floats(&f["PROFILE"]);
        let eig = parse_floats(&f["EIG"]);
        let got = score(&prof, &eig);
        let opt = |k: &str| -> Option<f64> {
            match f.get(k).map(|s| s.as_str()) {
                Some("null") | None => None,
                Some(v) => v.parse().ok(),
            }
        };
        let good = close_opt(Some(got.kink), opt("KINK"))
            && close_opt(Some(got.b1), opt("B1OUT"))
            && close_opt(got.spike, opt("SPIKE"))
            && close_opt(got.r, opt("R"))
            && close_opt(Some(got.weakness), opt("WEAKNESS"))
            && got.flagged == (f.get("FLAGGED").map(|s| s == "1").unwrap_or(false));
        let name = f.get("NAME").cloned().unwrap_or_default();
        if good {
            ok += 1;
            println!("  {:<20} OK  (weakness {:.6}, {})", name, got.weakness, if got.flagged { "FLAG" } else { "pass" });
        } else {
            fail += 1;
            println!("  {:<20} MISMATCH", name);
        }
    }
    println!("\nrust: {} conformant, {} mismatched", ok, fail);
    if fail > 0 {
        exit(1);
    }
}
