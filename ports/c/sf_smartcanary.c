/* SmartCanary rigidity scoring -- C port. Mirrors src/sf_smartcanary/scoring.py.
 * Build & run conformance:  cc -O2 -o sf_smartcanary sf_smartcanary.c -lm
 *                           ./sf_smartcanary ../../spec/conformance-vectors.txt
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define KINK_SCALE 0.12
#define B1_SCALE 0.8
#define SPIKE_FLOOR 150.0
#define FLAG_THRESHOLD 1.0
#define EPS 1e-9
#define MAXN 8192

static int cmpd(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static void linfit(const double *xs, const double *ys, int n, double *slope, double *icept) {
    double sx = 0, sy = 0;
    for (int i = 0; i < n; i++) { sx += xs[i]; sy += ys[i]; }
    double mx = sx / n, my = sy / n, sxx = 0, sxy = 0;
    for (int i = 0; i < n; i++) { sxx += (xs[i]-mx)*(xs[i]-mx); sxy += (xs[i]-mx)*(ys[i]-my); }
    *slope = sxx > 0 ? sxy / sxx : 0.0;
    *icept = my - *slope * mx;
}

static double median(double *v, int n) {
    if (n == 0) return 0.0;
    double *s = malloc(n * sizeof(double));
    memcpy(s, v, n * sizeof(double));
    qsort(s, n, sizeof(double), cmpd);
    double m = (n % 2) ? s[n/2] : 0.5 * (s[n/2 - 1] + s[n/2]);
    free(s);
    return m;
}

/* returns 1 and sets *out if defined, else 0 */
static int spacing_ratio(double *vals, int n, double *out) {
    double *s = malloc(n * sizeof(double));
    memcpy(s, vals, n * sizeof(double));
    qsort(s, n, sizeof(double), cmpd);
    double gaps[MAXN]; int ng = 0;
    for (int i = 1; i < n; i++) { double g = s[i]-s[i-1]; if (g > 1e-12) gaps[ng++] = g; }
    free(s);
    if (ng < 3) return 0;
    double sum = 0; int cnt = 0;
    for (int i = 1; i < ng; i++) {
        double a = gaps[i-1], b = gaps[i];
        sum += (a < b ? a : b) / (a > b ? a : b);
        cnt++;
    }
    *out = sum / cnt;
    return 1;
}

typedef struct { double kink, b1, weakness; double spike, r; int has_spike, has_r, flagged; } Report;

static Report score(const double *profile, int n, const double *eig, int m) {
    Report R; double xs[MAXN];
    for (int i = 0; i < n; i++) xs[i] = i;
    double slope, icept; linfit(xs, profile, n, &slope, &icept);
    double maxr = 0;
    for (int i = 0; i < n; i++) { double r = fabs(profile[i] - (slope*i + icept)); if (r > maxr) maxr = r; }
    double drop = fabs(profile[0] - profile[n-1]); if (drop < EPS) drop = EPS;
    R.kink = maxr / drop;
    double slope2, icept2; linfit(xs+1, profile+1, n-1, &slope2, &icept2);
    R.b1 = (icept2 - profile[0]) / drop;

    double lam[MAXN]; int nl = 0;
    for (int i = 0; i < m; i++) if (eig[i] > EPS) lam[nl++] = eig[i];
    double med = nl ? median(lam, nl) : 1.0;
    double spike_term = 0.0;
    R.has_spike = 0; R.has_r = 0;
    if (nl && med > 0) {
        R.spike = lam[nl-1] / med; R.has_spike = 1;
        if (R.spike > SPIKE_FLOOR) spike_term = R.spike / SPIKE_FLOOR;
        double logs[MAXN]; for (int i = 0; i < nl; i++) logs[i] = log(lam[i]);
        double rv; if (spacing_ratio(logs, nl, &rv)) { R.r = rv; R.has_r = 1; }
    }
    double w = R.b1 / B1_SCALE;
    if (R.kink / KINK_SCALE > w) w = R.kink / KINK_SCALE;
    R.weakness = w; R.flagged = (w >= FLAG_THRESHOLD);
    return R;
}

static int parse_floats(const char *s, double *out) {
    int n = 0; const char *p = s;
    while (*p) { char *end; double v = strtod(p, &end); if (end == p) break; out[n++] = v; p = end; }
    return n;
}
static int close_opt(int ha, double a, int hb, double b) {
    if (!ha || !hb) return ha == hb;
    return fabs(a - b) <= 1e-6;
}

int main(int argc, char **argv) {
    const char *path = argc > 1 ? argv[1] : "../../spec/conformance-vectors.txt";
    FILE *f = fopen(path, "r"); if (!f) { fprintf(stderr, "cannot open %s\n", path); return 2; }
    char line[1 << 20];
    char name[256] = "?"; double prof[MAXN], eig[MAXN]; int np = 0, ne = 0;
    double ek = 0, eb = 0, ew = 0, es = 0, er = 0; int hs = 0, hr = 0, ef = 0, have = 0;
    int ok = 0, fail = 0;

    #define PROCESS() do { if (have) { \
        Report R = score(prof, np, eig, ne); \
        int good = close_opt(1,R.kink,1,ek) && close_opt(1,R.b1,1,eb) && \
                   close_opt(R.has_spike,R.spike,hs,es) && close_opt(R.has_r,R.r,hr,er) && \
                   close_opt(1,R.weakness,1,ew) && (R.flagged == ef); \
        if (good) { ok++; printf("  %-20s OK  (weakness %.6f, %s)\n", name, R.weakness, R.flagged?"FLAG":"pass"); } \
        else { fail++; printf("  %-20s MISMATCH\n", name); } \
        have = 0; np = ne = 0; strcpy(name, "?"); } } while (0)

    while (fgets(line, sizeof line, f)) {
        if (line[0] == '\n' || line[0] == '\0') { PROCESS(); continue; }
        char *nl = strchr(line, '\n'); if (nl) *nl = '\0';
        char *sp = strchr(line, ' '); if (!sp) continue; *sp = '\0'; char *val = sp + 1;
        if (!strcmp(line, "NAME")) { strncpy(name, val, 255); }
        else if (!strcmp(line, "PROFILE")) { np = parse_floats(val, prof); have = 1; }
        else if (!strcmp(line, "EIG")) { ne = parse_floats(val, eig); }
        else if (!strcmp(line, "KINK")) { ek = strtod(val, 0); }
        else if (!strcmp(line, "B1OUT")) { eb = strtod(val, 0); }
        else if (!strcmp(line, "SPIKE")) { if (strcmp(val,"null")) { hs = 1; es = strtod(val,0);} else hs = 0; }
        else if (!strcmp(line, "R")) { if (strcmp(val,"null")) { hr = 1; er = strtod(val,0);} else hr = 0; }
        else if (!strcmp(line, "WEAKNESS")) { ew = strtod(val, 0); }
        else if (!strcmp(line, "FLAGGED")) { ef = (val[0] == '1'); }
    }
    PROCESS();
    fclose(f);
    printf("\nc: %d conformant, %d mismatched\n", ok, fail);
    return fail ? 1 : 0;
}
