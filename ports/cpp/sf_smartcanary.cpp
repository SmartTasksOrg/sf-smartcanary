// SmartCanary rigidity scoring -- C++ port. Mirrors src/sf_smartcanary/scoring.py.
// Build & run: c++ -O2 -std=c++17 -o sf_smartcanary sf_smartcanary.cpp
//              ./sf_smartcanary ../../spec/conformance-vectors.txt
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <optional>
#include <sstream>
#include <string>
#include <vector>

constexpr double KINK_SCALE = 0.12, B1_SCALE = 0.8, SPIKE_FLOOR = 150.0, FLAG_THRESHOLD = 1.0, EPS = 1e-9;

static std::pair<double, double> linfit(const std::vector<double>& xs, const std::vector<double>& ys) {
    size_t n = xs.size();
    double sx = 0, sy = 0;
    for (size_t i = 0; i < n; i++) { sx += xs[i]; sy += ys[i]; }
    double mx = sx / n, my = sy / n, sxx = 0, sxy = 0;
    for (size_t i = 0; i < n; i++) { sxx += (xs[i]-mx)*(xs[i]-mx); sxy += (xs[i]-mx)*(ys[i]-my); }
    double slope = sxx > 0 ? sxy / sxx : 0.0;
    return {slope, my - slope * mx};
}
static double median(std::vector<double> v) {
    if (v.empty()) return 0.0;
    std::sort(v.begin(), v.end());
    size_t n = v.size();
    return (n % 2) ? v[n/2] : 0.5 * (v[n/2 - 1] + v[n/2]);
}
static std::optional<double> spacing_ratio(std::vector<double> v) {
    std::sort(v.begin(), v.end());
    std::vector<double> gaps;
    for (size_t i = 1; i < v.size(); i++) { double g = v[i]-v[i-1]; if (g > 1e-12) gaps.push_back(g); }
    if (gaps.size() < 3) return std::nullopt;
    double sum = 0; int cnt = 0;
    for (size_t i = 1; i < gaps.size(); i++) { sum += std::min(gaps[i-1],gaps[i])/std::max(gaps[i-1],gaps[i]); cnt++; }
    return sum / cnt;
}
struct Report { double kink, b1, weakness; std::optional<double> spike, r; bool flagged; };

static Report score(const std::vector<double>& profile, const std::vector<double>& eig) {
    size_t n = profile.size();
    std::vector<double> xs(n); for (size_t i = 0; i < n; i++) xs[i] = (double)i;
    auto [slope, icept] = linfit(xs, profile);
    double maxr = 0; for (size_t i = 0; i < n; i++) maxr = std::max(maxr, std::fabs(profile[i]-(slope*i+icept)));
    double drop = std::max(std::fabs(profile[0]-profile[n-1]), EPS);
    double kink = maxr / drop;
    std::vector<double> xs1(xs.begin()+1, xs.end()), p1(profile.begin()+1, profile.end());
    auto [slope2, icept2] = linfit(xs1, p1);
    double b1 = (icept2 - profile[0]) / drop;
    std::vector<double> lam; for (double e : eig) if (e > EPS) lam.push_back(e);
    double med = lam.empty() ? 1.0 : median(lam);
    std::optional<double> spike, r; double spike_term = 0;
    if (!lam.empty() && med > 0) {
        spike = lam.back() / med;
        if (*spike > SPIKE_FLOOR) spike_term = *spike / SPIKE_FLOOR;
        std::vector<double> logs; for (double e : lam) logs.push_back(std::log(e));
        r = spacing_ratio(logs);
    }
    double w = std::max(b1 / B1_SCALE, kink / KINK_SCALE);
    return {kink, b1, w, spike, r, w >= FLAG_THRESHOLD};
}

static bool close_opt(std::optional<double> a, std::optional<double> b) {
    if (!a || !b) return a.has_value() == b.has_value();
    return std::fabs(*a - *b) <= 1e-6;
}
static std::vector<double> parse(const std::string& s) {
    std::vector<double> v; std::istringstream is(s); double x; while (is >> x) v.push_back(x); return v;
}

int main(int argc, char** argv) {
    std::string path = argc > 1 ? argv[1] : "../../spec/conformance-vectors.txt";
    std::ifstream in(path);
    if (!in) { std::fprintf(stderr, "cannot open %s\n", path.c_str()); return 2; }
    std::string line, name = "?";
    std::vector<double> prof, eig;
    double ek=0, eb=0, ew=0; std::optional<double> es, er; bool ef=false, have=false;
    int ok = 0, fail = 0;
    auto process = [&]() {
        if (!have) return;
        Report R = score(prof, eig);
        bool good = close_opt(R.kink, ek) && close_opt(R.b1, eb) && close_opt(R.spike, es) &&
                    close_opt(R.r, er) && close_opt(R.weakness, ew) && (R.flagged == ef);
        if (good) { ok++; std::printf("  %-20s OK  (weakness %.6f, %s)\n", name.c_str(), R.weakness, R.flagged?"FLAG":"pass"); }
        else { fail++; std::printf("  %-20s MISMATCH\n", name.c_str()); }
        have = false; prof.clear(); eig.clear(); name = "?";
    };
    while (std::getline(in, line)) {
        if (line.empty()) { process(); continue; }
        auto sp = line.find(' '); if (sp == std::string::npos) continue;
        std::string key = line.substr(0, sp), val = line.substr(sp + 1);
        if (key == "NAME") name = val;
        else if (key == "PROFILE") { prof = parse(val); have = true; }
        else if (key == "EIG") eig = parse(val);
        else if (key == "KINK") ek = std::stod(val);
        else if (key == "B1OUT") eb = std::stod(val);
        else if (key == "SPIKE") es = (val == "null") ? std::nullopt : std::optional<double>(std::stod(val));
        else if (key == "R") er = (val == "null") ? std::nullopt : std::optional<double>(std::stod(val));
        else if (key == "WEAKNESS") ew = std::stod(val);
        else if (key == "FLAGGED") ef = (val == "1");
    }
    process();
    std::printf("\ncpp: %d conformant, %d mismatched\n", ok, fail);
    return fail ? 1 : 0;
}
