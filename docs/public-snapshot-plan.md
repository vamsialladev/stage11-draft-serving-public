# Public snapshot plan: `vamsialladev/stage11-draft-serving-public`

> Simulated engagement, synthetic data. Prepared 2026-11-30. **Approved by the owner 2026-11-30**, in this order: fill
> the five gaps (row 4), export, run the leak guard and a secret scan on the exact tree, create the repo, get CI green,
> then link it from the case study draft.

## Approval checklist (yes / no)

| # | Decision | Yes / No |
|---|---|---|
| 1 | Publish a **fresh** public repo `vamsialladev/stage11-draft-serving-public` from `scripts/export_public.py` (one commit, no history), not a history rewrite of this private repo | |
| 2 | What's left out and withheld, as listed below (sealed split, its seed, per-case files of sealed runs, held-out and stress case IDs in prose) | |
| 3 | The CI guard `scripts/check_no_sealed.py` (fingerprints, label files, seed literals), with the trade-offs below | |
| 4 | Add the five files the portfolio standard requires that neither repo has yet: `SECURITY.md` (threat model + OWASP LLM Top 10), `CHANGELOG.md`, `Dockerfile`, `docs/ARCHITECTURE.md`, `docs/VIDEO_SCRIPT.md`; in this private repo first, then re-export | |
| 5 | After publishing: secret scanning, push protection and Dependabot alerts on; About text, topics and website link; then the case study may link to it | |

## Why a fresh repo

This repo's history holds the sealed split and its labels from M1.5 on (D-012 said a public release needs a fresh
repo or a history rewrite). A fresh repo from an export is simpler to check than a rewrite. The private repo stays the
working repo, and its CI and history are untouched.

## What the export does (`scripts/export_public.py`)

| Item | Public snapshot | Why |
|---|---|---|
| `eval/sealed/` (80 held-out + 30 stress cases, labels, 13 documents, wording sample, manifests) | **left out** | The comparison set stays private so results can't be tuned toward it |
| The sealed seed | **withheld**: code reads `S11_SEALED_SEED` (unset publicly); text says "[private seed]" | **Stage 9's generator is public, so the seed alone would regenerate the sealed cases and labels** |
| Sealed runs (28): `results.jsonl`, `attempts.jsonl`, `requests.jsonl`, `wording_drafts.jsonl` | **left out**; each keeps `manifest.json`, `summary.json`, `summary.md`, `run-conditions.json` | Per-case outcomes, points and kept draft text would reveal answers |
| `HO-…` / `ST-…` case IDs in docs and results text | written `HO-xxx` / `ST-xxx` | No prose ties a sealed case to its expected outcome (e.g. the two D11 held-out cases). Stage 9's public IDs share the format and are withheld too |
| Comparison output (`results/compare/`) | per-case lists removed | Same reason |
| `tests/test_sealed_split.py` | left out | It checks the private seal itself |
| One test needing sealed per-case results | skipped with the reason "needs the private sealed split" (never deleted or weakened) | Runs in the private CI |
| `README.md` | **new**: current results, and "a published snapshot of a private working repo" | The private README is out of date (it predates every measurement) |
| `scripts/check_no_sealed.py`, `scripts/sealed_fingerprints.json`, `.github/workflows/sealed-data-check.yml`, `tests/test_public_snapshot.py` | **added** | The CI check |
| Author | `Vamsi Alla <339370878+vamsialladev@users.noreply.github.com>` (as D-012) | No private address |

Built and checked locally (2026-11-30), with a throwaway copy in the session scratchpad and no GitHub:
- 467 files kept and 87 dropped; 19 rewritten; 28 sealed runs trimmed; one fresh commit.
- **The check is clean on the snapshot.** No `eval/sealed/`, no file containing the seed; 0 broken relative links.
- The snapshot's own suite: **156 passed, 2 skipped** (the private-only test; a Linux-bash test). Ruff check and
  format are clean. Output: `results/local/pytest-public-snapshot-2026-11-30.txt`.

## The CI guard (`check_no_sealed.py`): it can't hold the data it guards

1. **Fingerprints.** The export hashes (SHA-256) every normalised sentence of 16+ characters from the sealed cases,
   labels and documents, minus any sentence that also occurs in Stage 9's public datasets: **660 hashes**. The check
   splits every tracked file the same way and fails on any match.
2. **Label files:** any file with the label schema's `expected_outcome` key, or any path under `eval/sealed/`.
3. **Seed literals:** any `seed … <6+ digits>` or `SEED = <digits>` except Stage 9's public seed and the raw-load
   prompt seed. The private seed's own hash is deliberately **not** stored: a date-like seed's hash is easy to reverse.

**Tested by planting the real data** in a throwaway copy, never committed:
- all 110 sealed case lines were caught (110/110; with 24-character sentences only 105, so 16 was chosen);
- both case-label files were flagged by `expected_outcome`;
- all 13 document-label lines were caught.
`tests/test_public_snapshot.py` plants synthetic data in a temporary folder on every CI run.

**Trade-offs, stated:**
- **Shared sentences aren't fingerprinted.** Sentences from Stage 9's public phrase bank already appear in public
  data, so they're skipped. A sealed case is still caught by its unique sentences (all 110 have one).
- **Short fingerprints can be guessed.** A 16-character sentence such as "confirmation ml 1234" can be brute-forced,
  revealing that an ID exists in the sealed set. That reveals IDs, not labels.
- **Manifests keep IDs.** Sealed runs' manifests still list the case IDs they ran, without any outcome.

## Steps to publish (only after "yes" to rows 1–3; row 4 first if approved)

```powershell
vendor/stage9/.venv/Scripts/python.exe scripts/export_public.py --out ../stage11-public-release
```

```powershell
gh repo create vamsialladev/stage11-draft-serving-public --public --description "Self-host or API? Serving an AI support-drafting step, decided by measurement (simulated engagement, synthetic data)" --homepage https://vamsialla.com
```

```powershell
git -C ../stage11-public-release remote add origin https://github.com/vamsialladev/stage11-draft-serving-public.git
```

```powershell
git -C ../stage11-public-release -c credential.helper= -c "credential.helper=!gh auth git-credential" push -u origin main
```

Then: turn on secret scanning, push protection and Dependabot alerts; add topics; confirm CI, including the sealed
data check, is green; and only then add the repo link to the case study.

## Open items

- The incomplete first build (`C:\projects\project1\stage11-draft-serving-public`) was deleted on 2026-12-01 with the
  owner's OK (verification row 142).
- The private repo's own README is out of date. The public README replaces it in the snapshot only.

## Published (2026-12-01)

- **https://github.com/vamsialladev/stage11-draft-serving-public**: public; secret scanning, push protection and
  Dependabot alerts turned on **before** the first push. Description, website and topics set.
- **Commit `b208411` (tag `v1.0.0`)** is the exported tree, scanned before the push:
  - the leak guard was clean;
  - none of the three real key values was found;
  - a gitleaks-style pattern and entropy scan (`public/prepush_secret_scan.py`) found 0 of 481 files, after
    catching 3/3 planted fakes;
  - GitHub push protection accepted the push.

  gitleaks itself couldn't run before the push: Docker Desktop didn't start here, and downloading a binary needs the
  owner's OK.
- **The first CI run** passed tests, lint, the link check, the dependency audit and the sealed-data check. Two
  failures:
  - gitleaks flagged the 4 known false positives in `eval/stage9-pin.json`. They are SHA-256 hashes of public Stage
    9 files, recomputed and matched; the private repo ignores the same 4, but by its own commit IDs.
  - The Docker build failed: `/app` was owned by root.
- **Commit `1d2c23e` (tag `v1.0.1`)** fixes both. **All three workflows are green**: CI, Docker (image built,
  tests inside), and the sealed-data check.
- **Updating it later:** make the change here first, then copy the changed files into the public repo (never
  `eval/sealed/` or `public/`). Run `check_no_sealed.py` and `public/prepush_secret_scan.py` on that tree
  before every push.
