# M6 setup: what the owner creates on RunPod (approved 2026-11-27, to run only after M2)

> The owner's approval: **RunPod, cap $25 of the $40 GPU budget**, to run only after M2 is complete. Nothing in this
> page spends money; provisioning happens later, with each session's estimate and teardown logged in `docs/spend.md`.
> Keys never go into chat: they go into `.env` through a hidden prompt.

## 1. Account and payment (in RunPod's console, by you)

1. Create the account at https://www.runpod.io (or use an existing one). Turn on two-factor sign-in.
2. **Billing:** add **$25** of credit (the approved cap). Make sure **automatic top-up / auto-recharge is off**, so
   the balance is a hard stop: when it reaches $0, pods stop. (RunPod's minimum purchase and the exact switch name
   are on its billing page; check them there.)
3. **API key:** Settings → API Keys → create a key named `stage11-m6`. It needs permission to create and delete pods
   (read and write). Copy it once; don't paste it anywhere but the prompt below.

## 2. Put the keys into `.env` (on this laptop, by you)

From `C:\projects\project1\stage11-draft-serving` in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\set_env_secret.ps1 -Name RUNPOD_API_KEY
```

Paste the RunPod key at the hidden prompt and press Enter. Then make the key that protects the vLLM server (a new
random value, nothing to paste):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\set_env_secret.ps1 -Name S11_VLLM_API_KEY -Generate
```

Then record your GPU cap (not a secret; type `25` at the prompt):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\set_env_secret.ps1 -Name S11_GPU_CAP_USD
```

Each prints only `set <NAME> in .env`. `.env` is git-ignored, and the script refuses to write if it ever isn't. Check
all three, without any value shown:

```powershell
vendor\stage9\.venv\Scripts\python.exe -m s11.preflight --profile gpu-runpod
```

It should say `profile gpu-runpod: READY`. A cap above $25 shows as invalid.

## 3. Ready on my side

- **Preflight profile `gpu-runpod`:** checks `RUNPOD_API_KEY`, `S11_VLLM_API_KEY` and `S11_GPU_CAP_USD` (at most
  $25), prints set / missing / invalid only.
- **`runpodctl` v3.1.1** (owner-approved 2026-11-28): official release, SHA-256 checked against GitHub's digest and
  the release's checksums file; in `tools/runpodctl-v3.1.1/` (git-ignored). Details in `docs/datasets-and-models.md`.

## 4. Status (2026-11-28)

The owner reports: **$25 prepaid credit, no saved card, Auto-Pay off**, and a **restricted API key**: Pods and
Volumes read/write; Templates, Catalog, Billing and Account read; GraphQL none. Stored with `set_env_secret.ps1`.

- **Preflight (no spend, no network call), against the main checkout's `.env`:** `RUNPOD_API_KEY: set`;
  `S11_VLLM_API_KEY: missing`; `S11_GPU_CAP_USD: missing`, so the profile is NOT READY until the last two commands in
  section 2 are run. (Run from a worktree, preflight reads that worktree's own `.env`; run it from the main checkout.)
- **Scopes (from `runpodctl` v3.1.1's source at the tag, `internal/api/`):** pods (`create`, `list`, `get`, `stop`,
  `delete`), network volumes, GPU types, datacenters and billing use the REST API (`https://api.runpod.io/v2`), so
  the key's scopes cover everything M6 needs. **GraphQL is used only by** `runpodctl user` (account and balance),
  serverless endpoints, the hub and template create/update. M6 needs none of them: the balance check uses
  `runpodctl billing` and the owner's console, and no template is created. **No GraphQL scope is needed.**
- **Secure Cloud only** (the owner's rule): every `pod create` passes `--cloud-type SECURE` explicitly (the CLI's
  default is also SECURE, but the command doesn't rely on it); a pod that isn't Secure Cloud is deleted at once.
  Note: `pod create` also makes a container disk; `--volume-in-gb` would add a pod volume that is billed while the
  pod exists, and no network volume is created unless a decision record says why.

## 5. What I do after M2 and your "RunPod is set up", before any spend

1. Pin the vLLM image tag and the Qwen3-8B revision in a decision record.
2. Show you the session's estimate (hours × price) and the teardown command, then start config 1 on **Secure Cloud**.
3. After every session: `runpodctl pod delete <id>` and `runpodctl pod list --all` as proof, logged. At the end of
   M6: `runpodctl pod list --all` and `runpodctl network-volume list` both empty, recorded in `docs/spend.md`.
