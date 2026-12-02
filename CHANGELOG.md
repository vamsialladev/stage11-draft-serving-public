# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions:
[Semantic Versioning](https://semver.org/). Simulated engagement, synthetic data. Every number traces to `docs/` and
`results/`.

## [Unreleased]

### Added

- The Serving Decision Explorer is live on Streamlit Community Cloud
  (<https://stage11-serving-explorer.streamlit.app/>); README and `docs/explorer.md` link it.
- A 2:05 AI-narrated demo video (`docs/video/demo-ai-voice.mp4`, captions `.srt`, poster `.jpg`), recorded with
  Playwright from the case study and the live explorer; README poster under the demo slot; `docs/VIDEO_SCRIPT.md`
  rewritten as the shot list, tested inputs, number sources and the exact narration.

### Fixed

- Explorer: long metric values ("78/80 in each of 3 runs", "95.8% (230/240): meets it") wrap instead of ending in an
  ellipsis that hid the count.

## [1.1.0] - 2026-12-01

### Added

- **Serving Decision Explorer** (`explorer/`): a Streamlit app over the stored results. Properties (2, 20, 100 or
  custom), serving option and traffic pattern in; cost per case and per month, p50 / p95 draft time, case success,
  false approvals, the 90% rule and a recommendation out, each with its source. Projections are labelled. No model
  calls, no keys, no sealed data. Its tests trace every displayed number to a file, and CI runs them in their own job
  with the app's own requirements. Design: `docs/explorer.md`.
- `.streamlit/config.toml`: the site's palette; usage statistics off.

## [1.0.1] - 2026-12-01

### Fixed

- Docker: `/app` is now owned by the image's non-root user (the first build failed cloning Stage 9: permission
  denied).
- gitleaks: the four known false positives in `eval/stage9-pin.json` (SHA-256 hashes of public Stage 9 files) are
  listed by exact fingerprint for this repo's first commit, as in the private repo.

## [1.0.0] - 2026-11-30

The first public release: a snapshot of the private working repo, without the sealed comparison split.

### Added

- `SECURITY.md` (threat model, OWASP LLM Top 10 mapping), `docs/ARCHITECTURE.md`, `docs/VIDEO_SCRIPT.md`, a
  `Dockerfile` with a CI job that builds it and runs the tests inside.
- The public snapshot export and its CI guard: `scripts/check_no_sealed.py` (sentence fingerprints, label files,
  seed literals); `docs/public-snapshot-plan.md`.

### Results in this release

- **Arm B (rules, templates, exact cache; the API for the rest)** against arm A (the API alone), on the sealed
  held-out split, 3 runs each. Case success +0.0 pp [0, 0] and draft rate +0.8 pp [−0.8, +2.5], both non-inferior.
  0 false approvals. Draft median 1.05 s against 9.95 s. $0.00056 per case against $0.00177 (D-025).
- **Arm B rule v3:** a privacy decline for questions about another member (D-026). On a second look at the sealed
  split: 7/7 such requests declined, and held-out unchanged at 78/80.
- **Arm C (Qwen3-8B on vLLM):** failed its pre-registered dev rule on an L4 (80%) and an L40S (85%), with the same
  false approval on both (D-019, D-024). Cost model: 12× to 1,407× the API per case at 2–100 properties (projection).

## Pre-release history (private repo, summarised)

- **M6x, 2026-11-29 to 30:** the faster-GPU experiment, pre-registered (D-021). Attempt 1's harness was killed after a
  standby (D-023); attempt 2 failed the dev rule (D-024).
- **M6, 2026-11-28 to 29:** arm C on RunPod. A crash loop was traced to the KV cache size with a self-diagnosing pod
  (D-016 to D-018); both configs failed the dev rule (D-019).
- **M5, 2026-11-27 to 30:** arm B built (D-010), frozen and measured (D-022, D-025); rule v3 (D-026).
- **M4, 2026-11-27:** a local gateway with explicit overload answers (D-009).
- **M2, 2026-11-26 to 29:** arm A measured on the sealed split (D-005 to D-007, D-014).
- **M1.5, 2026-11-25:** the sealed split (D-001 to D-004).

[Unreleased]: https://github.com/vamsialladev/stage11-draft-serving-public/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/vamsialladev/stage11-draft-serving-public/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/vamsialladev/stage11-draft-serving-public/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/vamsialladev/stage11-draft-serving-public/releases/tag/v1.0.0
