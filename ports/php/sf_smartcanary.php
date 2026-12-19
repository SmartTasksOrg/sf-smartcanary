<?php
// SmartCanary rigidity scoring -- PHP port. Mirrors src/sf_smartcanary/scoring.py.
// Run conformance: php sf_smartcanary.php ../../spec/conformance-vectors.txt
declare(strict_types=1);

const KINK_SCALE = 0.12;
const B1_SCALE = 0.8;
const SPIKE_FLOOR = 150.0;
const FLAG_THRESHOLD = 1.0;
const EPS = 1e-9;

function linfit(array $xs, array $ys): array {
    $n = count($xs);
    $mx = array_sum($xs) / $n;
    $my = array_sum($ys) / $n;
    $sxx = 0.0; $sxy = 0.0;
    for ($i = 0; $i < $n; $i++) { $sxx += ($xs[$i]-$mx)**2; $sxy += ($xs[$i]-$mx)*($ys[$i]-$my); }
    $slope = $sxx > 0 ? $sxy/$sxx : 0.0;
    return [$slope, $my - $slope*$mx];
}
function median_(array $v): float {
    $s = $v; sort($s); $n = count($s);
    if ($n === 0) return 0.0;
    return $n % 2 ? $s[intdiv($n,2)] : 0.5*($s[$n/2 - 1] + $s[$n/2]);
}
function spacing_ratio(array $vals) {
    $s = $vals; sort($s); $gaps = [];
    for ($i = 1; $i < count($s); $i++) { $g = $s[$i]-$s[$i-1]; if ($g > 1e-12) $gaps[] = $g; }
    if (count($gaps) < 3) return null;
    $sum = 0.0; $cnt = 0;
    for ($i = 1; $i < count($gaps); $i++) { $sum += min($gaps[$i-1],$gaps[$i])/max($gaps[$i-1],$gaps[$i]); $cnt++; }
    return $sum/$cnt;
}
function score(array $profile, array $eig): array {
    $n = count($profile); $xs = range(0, $n-1);
    [$slope, $icept] = linfit($xs, $profile);
    $maxr = 0.0; for ($i=0;$i<$n;$i++){ $r=abs($profile[$i]-($slope*$i+$icept)); if($r>$maxr)$maxr=$r; }
    $drop = max(abs($profile[0]-$profile[$n-1]), EPS);
    $kink = $maxr/$drop;
    [$slope2, $icept2] = linfit(array_slice($xs,1), array_slice($profile,1));
    $b1 = ($icept2 - $profile[0])/$drop;
    $lam = array_values(array_filter($eig, fn($e)=>$e>EPS));
    $med = count($lam)?median_($lam):1.0;
    $spike = (count($lam) && $med>0) ? $lam[count($lam)-1]/$med : NAN;
    $logs = array_map('log', $lam);
    $r = count($lam)?spacing_ratio($logs):null;
    $spiketerm = (is_finite($spike) && $spike>SPIKE_FLOOR) ? $spike/SPIKE_FLOOR : 0.0;
    $weak = max($b1/B1_SCALE, $kink/KINK_SCALE);
    return ['kink'=>$kink,'b1_out'=>$b1,'spike'=>is_finite($spike)?$spike:null,'r_stat'=>$r,
            'weakness'=>$weak,'flagged'=>$weak>=FLAG_THRESHOLD];
}

// ---- conformance runner ----
function close_($a,$b){ if($a===null||$b===null) return $a===$b; return abs($a-$b)<=1e-6; }
$path = $argv[1] ?? __DIR__.'/../../spec/conformance-vectors.txt';
$blocks = preg_split('/\n\s*\n/', trim(file_get_contents($path)));
$ok=0; $fail=0;
foreach ($blocks as $b) {
    $f=[]; foreach (explode("\n", trim($b)) as $line){ $p=explode(' ', trim($line),2); $f[$p[0]] = $p[1]??''; }
    if (!isset($f['PROFILE'])) continue;
    $prof = array_map('floatval', explode(' ', trim($f['PROFILE'])));
    $eig = array_map('floatval', explode(' ', trim($f['EIG'])));
    $got = score($prof, $eig);
    $exp = ['kink'=>floatval($f['KINK']),'b1_out'=>floatval($f['B1OUT']),
            'spike'=>$f['SPIKE']==='null'?null:floatval($f['SPIKE']),
            'r_stat'=>$f['R']==='null'?null:floatval($f['R']),
            'weakness'=>floatval($f['WEAKNESS']),'flagged'=>$f['FLAGGED']==='1'];
    $okr = close_($got['kink'],$exp['kink']) && close_($got['b1_out'],$exp['b1_out'])
         && close_($got['spike'],$exp['spike']) && close_($got['r_stat'],$exp['r_stat'])
         && close_($got['weakness'],$exp['weakness']) && $got['flagged']===$exp['flagged'];
    $name = $f['NAME'] ?? '?';
    if ($okr){ $ok++; printf("  %-20s OK  (weakness %.6f, %s)\n",$name,$got['weakness'],$got['flagged']?'FLAG':'pass'); }
    else { $fail++; printf("  %-20s MISMATCH\n",$name); }
}
printf("\nphp: %d conformant, %d mismatched\n",$ok,$fail);
exit($fail?1:0);
