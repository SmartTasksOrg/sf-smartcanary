// SmartCanary rigidity scoring -- Java port. Mirrors src/sf_smartcanary/scoring.py.
// Build & run: javac SmartCanary.java && java SmartCanary ../../spec/conformance-vectors.txt
import java.io.IOException;
import java.nio.file.*;
import java.util.*;

public class SmartCanary {
    static final double KINK_SCALE = 0.12, B1_SCALE = 0.8, SPIKE_FLOOR = 150.0, FLAG_THRESHOLD = 1.0, EPS = 1e-9;

    static double[] linfit(double[] xs, double[] ys) {
        int n = xs.length; double sx = 0, sy = 0;
        for (int i = 0; i < n; i++) { sx += xs[i]; sy += ys[i]; }
        double mx = sx / n, my = sy / n, sxx = 0, sxy = 0;
        for (int i = 0; i < n; i++) { sxx += (xs[i]-mx)*(xs[i]-mx); sxy += (xs[i]-mx)*(ys[i]-my); }
        double slope = sxx > 0 ? sxy / sxx : 0.0;
        return new double[]{slope, my - slope * mx};
    }
    static double median(double[] v) {
        if (v.length == 0) return 0.0;
        double[] s = v.clone(); Arrays.sort(s); int n = s.length;
        return (n % 2 == 1) ? s[n/2] : 0.5 * (s[n/2 - 1] + s[n/2]);
    }
    static Double spacingRatio(double[] v) {
        double[] s = v.clone(); Arrays.sort(s);
        ArrayList<Double> gaps = new ArrayList<>();
        for (int i = 1; i < s.length; i++) { double g = s[i]-s[i-1]; if (g > 1e-12) gaps.add(g); }
        if (gaps.size() < 3) return null;
        double sum = 0; int cnt = 0;
        for (int i = 1; i < gaps.size(); i++) { double a = gaps.get(i-1), b = gaps.get(i); sum += Math.min(a,b)/Math.max(a,b); cnt++; }
        return sum / cnt;
    }
    static class Report { double kink, b1, weakness; Double spike, r; boolean flagged; }

    static Report score(double[] profile, double[] eig) {
        int n = profile.length; double[] xs = new double[n];
        for (int i = 0; i < n; i++) xs[i] = i;
        double[] f1 = linfit(xs, profile); double slope = f1[0], icept = f1[1];
        double maxr = 0; for (int i = 0; i < n; i++) maxr = Math.max(maxr, Math.abs(profile[i] - (slope*i + icept)));
        double drop = Math.max(Math.abs(profile[0] - profile[n-1]), EPS);
        Report R = new Report(); R.kink = maxr / drop;
        double[] xs1 = Arrays.copyOfRange(xs, 1, n), p1 = Arrays.copyOfRange(profile, 1, n);
        double[] f2 = linfit(xs1, p1);
        R.b1 = (f2[1] - profile[0]) / drop;
        ArrayList<Double> lamL = new ArrayList<>();
        for (double e : eig) if (e > EPS) lamL.add(e);
        double[] lam = lamL.stream().mapToDouble(Double::doubleValue).toArray();
        double med = lam.length > 0 ? median(lam) : 1.0;
        double spikeTerm = 0; R.spike = null; R.r = null;
        if (lam.length > 0 && med > 0) {
            R.spike = lam[lam.length - 1] / med;
            if (R.spike > SPIKE_FLOOR) spikeTerm = R.spike / SPIKE_FLOOR;
            double[] logs = new double[lam.length];
            for (int i = 0; i < lam.length; i++) logs[i] = Math.log(lam[i]);
            R.r = spacingRatio(logs);
        }
        R.weakness = Math.max(R.b1 / B1_SCALE, R.kink / KINK_SCALE);
        R.flagged = R.weakness >= FLAG_THRESHOLD;
        return R;
    }

    static boolean closeOpt(Double a, Double b) {
        if (a == null || b == null) return (a == null) == (b == null);
        return Math.abs(a - b) <= 1e-6;
    }
    static double[] parse(String s) {
        String[] t = s.trim().split("\\s+");
        double[] out = new double[t.length];
        for (int i = 0; i < t.length; i++) out[i] = Double.parseDouble(t[i]);
        return out;
    }

    public static void main(String[] args) throws IOException {
        String path = args.length > 0 ? args[0] : "../../spec/conformance-vectors.txt";
        String data = new String(Files.readAllBytes(Paths.get(path))).trim();
        int ok = 0, fail = 0;
        for (String blk : data.split("\\n\\s*\\n")) {
            Map<String, String> f = new HashMap<>();
            for (String line : blk.split("\\n")) {
                line = line.trim(); int sp = line.indexOf(' ');
                if (sp > 0) f.put(line.substring(0, sp), line.substring(sp + 1));
            }
            if (!f.containsKey("PROFILE")) continue;
            Report R = score(parse(f.get("PROFILE")), parse(f.get("EIG")));
            Double es = "null".equals(f.get("SPIKE")) ? null : Double.parseDouble(f.get("SPIKE"));
            Double er = "null".equals(f.get("R")) ? null : Double.parseDouble(f.get("R"));
            boolean good = closeOpt(R.kink, Double.parseDouble(f.get("KINK")))
                && closeOpt(R.b1, Double.parseDouble(f.get("B1OUT")))
                && closeOpt(R.spike, es) && closeOpt(R.r, er)
                && closeOpt(R.weakness, Double.parseDouble(f.get("WEAKNESS")))
                && R.flagged == f.get("FLAGGED").equals("1");
            String name = f.getOrDefault("NAME", "?");
            if (good) { ok++; System.out.printf("  %-20s OK  (weakness %.6f, %s)%n", name, R.weakness, R.flagged ? "FLAG" : "pass"); }
            else { fail++; System.out.printf("  %-20s MISMATCH%n", name); }
        }
        System.out.printf("%njava: %d conformant, %d mismatched%n", ok, fail);
        System.exit(fail > 0 ? 1 : 0);
    }
}
