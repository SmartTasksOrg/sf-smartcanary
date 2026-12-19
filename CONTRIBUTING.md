# Contributing

Thanks for helping. Two kinds of contribution are especially welcome:

1. **Ports.** Implement the scoring contract in another language. Load `spec/rigidity-spec.json`, read
   `spec/conformance-vectors.json`, and match the Python reference to 1e-6. See `ports/README.md` and
   `ports/CONFORMANCE.md`. Add your port under `ports/<lang>/` and wire it into `ports/conformance/run.sh`.
2. **Reducers & constructions.** Better lattice-reduction adapters, and more benchmark constructions (weak and
   secure) for the scoreboard.

## Dev setup

```bash
pip install -e ".[dev,fpylll]"
pytest
python tools/export_spec.py          # regenerate the spec + conformance vectors
bash ports/conformance/run.sh        # check all ports
```

## Ground rules

- Keep `src/sf_smartcanary/scoring.py` pure-Python (standard library only); it is the portable contract.
- Never weaken the honesty: this is a canary, not a break; a pass is not a proof of security. Don't claim it
  breaks ML-KEM / ML-DSA or any secure scheme.
- Follow responsible disclosure for any real weakness found in a deployed scheme.
