#!/usr/bin/env node
// Conformance runner: load the Python-generated vectors and check the Node port matches to 1e-6.
'use strict';
const fs = require('fs');
const path = require('path');
const { scoreFromMeasurements, SPEC_VERSION } = require('./sf_smartcanary.js');

const vfile = process.argv[2] || path.join(__dirname, '..', '..', 'spec', 'conformance-vectors.json');
const data = JSON.parse(fs.readFileSync(vfile, 'utf8'));
const TOL = 1e-6;
let ok = 0, fail = 0;

function close(a, b) {
  if (a === null || b === null) return a === b;
  return Math.abs(a - b) <= TOL;
}

for (const v of data.vectors) {
  const got = scoreFromMeasurements(v.profile, v.eigenvalues);
  const exp = v.expected;
  const checks = ['kink', 'b1_out', 'spike', 'r_stat', 'weakness'].every((k) => close(got[k], exp[k]))
    && got.flagged === exp.flagged;
  if (checks) { ok++; console.log(`  ${v.name.padEnd(20)} OK  (weakness ${got.weakness}, ${got.flagged ? 'FLAG' : 'pass'})`); }
  else { fail++; console.log(`  ${v.name.padEnd(20)} MISMATCH`); console.log('    got', JSON.stringify(got)); console.log('    exp', JSON.stringify(exp)); }
}
console.log(`\nspec ${SPEC_VERSION}: ${ok} conformant, ${fail} mismatched`);
process.exit(fail ? 1 : 0);
