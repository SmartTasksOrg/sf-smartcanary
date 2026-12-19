# Publishing

The published artifact is this `sf_smartcanary/` directory. Everything in the sibling `private/` folder stays
private and never ships (see `../PRIVATE-README.md`).

## PyPI (Python)

```bash
python -m pip install --upgrade build twine
python -m build                 # builds sdist + wheel into dist/
twine check dist/*
twine upload dist/*             # needs a PyPI token in ~/.pypirc or TWINE_PASSWORD
```

Version comes from `src/sf_smartcanary/_version.py` (hatchling dynamic version). Bump it, update `CHANGELOG.md`,
tag `v<version>`, then build and upload. The `examples/github-actions-release.yml` workflow does this on tag push.

## npm (Node port)

```bash
cd ports/node && npm publish --access public
```

## Before any publish
Run the release checklist in `../private/RELEASE-CHECKLIST.md`: tests green, `python tools/export_spec.py` clean,
`bash ports/conformance/run.sh` all conformant, scoreboard regenerated, no secrets (scan with SmartPangolin).
