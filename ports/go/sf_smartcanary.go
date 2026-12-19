// SmartCanary rigidity scoring -- Go port. Mirrors src/sf_smartcanary/scoring.py.
// Run conformance: go run sf_smartcanary.go ../../spec/conformance-vectors.txt
package main

import (
	"bufio"
	"fmt"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
)

const (
	kinkScale  = 0.12
	b1Scale    = 0.8
	spikeFloor = 150.0
	flagThresh = 1.0
	eps        = 1e-9
)

func linfit(xs, ys []float64) (float64, float64) {
	n := float64(len(xs))
	var sx, sy float64
	for i := range xs {
		sx += xs[i]
		sy += ys[i]
	}
	mx, my := sx/n, sy/n
	var sxx, sxy float64
	for i := range xs {
		sxx += (xs[i] - mx) * (xs[i] - mx)
		sxy += (xs[i] - mx) * (ys[i] - my)
	}
	slope := 0.0
	if sxx > 0 {
		slope = sxy / sxx
	}
	return slope, my - slope*mx
}

func median(v []float64) float64 {
	if len(v) == 0 {
		return 0
	}
	s := append([]float64(nil), v...)
	sort.Float64s(s)
	n := len(s)
	if n%2 == 1 {
		return s[n/2]
	}
	return 0.5 * (s[n/2-1] + s[n/2])
}

func spacingRatio(vals []float64) (float64, bool) {
	s := append([]float64(nil), vals...)
	sort.Float64s(s)
	var gaps []float64
	for i := 1; i < len(s); i++ {
		if g := s[i] - s[i-1]; g > 1e-12 {
			gaps = append(gaps, g)
		}
	}
	if len(gaps) < 3 {
		return 0, false
	}
	var sum float64
	cnt := 0
	for i := 1; i < len(gaps); i++ {
		sum += math.Min(gaps[i-1], gaps[i]) / math.Max(gaps[i-1], gaps[i])
		cnt++
	}
	return sum / float64(cnt), true
}

type report struct {
	kink, b1Out, weakness float64
	spike, rStat          *float64
	flagged               bool
}

func score(profile, eig []float64) report {
	n := len(profile)
	xs := make([]float64, n)
	for i := range xs {
		xs[i] = float64(i)
	}
	slope, icept := linfit(xs, profile)
	maxr := 0.0
	for i := 0; i < n; i++ {
		if r := math.Abs(profile[i] - (slope*float64(i) + icept)); r > maxr {
			maxr = r
		}
	}
	drop := math.Max(math.Abs(profile[0]-profile[n-1]), eps)
	kink := maxr / drop
	_, icept2 := linfit(xs[1:], profile[1:])
	b1 := (icept2 - profile[0]) / drop

	var lam []float64
	for _, e := range eig {
		if e > eps {
			lam = append(lam, e)
		}
	}
	med := 1.0
	if len(lam) > 0 {
		med = median(lam)
	}
	var spikePtr, rPtr *float64
	spikeTerm := 0.0
	if len(lam) > 0 && med > 0 {
		sp := lam[len(lam)-1] / med
		spikePtr = &sp
		if sp > spikeFloor {
			spikeTerm = sp / spikeFloor
		}
		logs := make([]float64, len(lam))
		for i, e := range lam {
			logs[i] = math.Log(e)
		}
		if rv, ok := spacingRatio(logs); ok {
			rPtr = &rv
		}
	}
	weak := math.Max(b1/b1Scale, kink/kinkScale)
	_ = spikeTerm
	return report{kink, b1, weak, spikePtr, rPtr, weak >= flagThresh}
}

func closeF(a, b *float64) bool {
	if a == nil || b == nil {
		return a == nil && b == nil
	}
	return math.Abs(*a-*b) <= 1e-6
}
func fp(x float64) *float64 { return &x }

func main() {
	path := "../../spec/conformance-vectors.txt"
	if len(os.Args) > 1 {
		path = os.Args[1]
	}
	data, err := os.ReadFile(path)
	if err != nil {
		fmt.Println("cannot read", path, err)
		os.Exit(2)
	}
	ok, fail := 0, 0
	for _, blk := range strings.Split(strings.TrimSpace(string(data)), "\n\n") {
		f := map[string]string{}
		sc := bufio.NewScanner(strings.NewReader(blk))
		for sc.Scan() {
			parts := strings.SplitN(strings.TrimSpace(sc.Text()), " ", 2)
			if len(parts) == 2 {
				f[parts[0]] = parts[1]
			}
		}
		if f["PROFILE"] == "" {
			continue
		}
		prof := parseFloats(f["PROFILE"])
		eig := parseFloats(f["EIG"])
		got := score(prof, eig)
		expKink, _ := strconv.ParseFloat(f["KINK"], 64)
		expB1, _ := strconv.ParseFloat(f["B1OUT"], 64)
		expW, _ := strconv.ParseFloat(f["WEAKNESS"], 64)
		var expSpike, expR *float64
		if f["SPIKE"] != "null" {
			v, _ := strconv.ParseFloat(f["SPIKE"], 64)
			expSpike = fp(v)
		}
		if f["R"] != "null" {
			v, _ := strconv.ParseFloat(f["R"], 64)
			expR = fp(v)
		}
		okr := closeF(fp(got.kink), fp(expKink)) && closeF(fp(got.b1Out), fp(expB1)) &&
			closeF(got.spike, expSpike) && closeF(got.rStat, expR) &&
			closeF(fp(got.weakness), fp(expW)) && got.flagged == (f["FLAGGED"] == "1")
		name := f["NAME"]
		if okr {
			ok++
			verdict := "pass"
			if got.flagged {
				verdict = "FLAG"
			}
			fmt.Printf("  %-20s OK  (weakness %.6f, %s)\n", name, got.weakness, verdict)
		} else {
			fail++
			fmt.Printf("  %-20s MISMATCH\n", name)
		}
	}
	fmt.Printf("\ngo: %d conformant, %d mismatched\n", ok, fail)
	if fail > 0 {
		os.Exit(1)
	}
}

func parseFloats(s string) []float64 {
	fields := strings.Fields(s)
	out := make([]float64, len(fields))
	for i, t := range fields {
		out[i], _ = strconv.ParseFloat(t, 64)
	}
	return out
}
