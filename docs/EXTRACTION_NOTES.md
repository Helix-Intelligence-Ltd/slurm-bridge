# Extraction Notes

This repository is a clean extraction from the Aureon Isambard bridge work.

The original code proved that a persistent controller host can safely coordinate work on a Slurm cluster through short-lived SSH access, resumable transfers, receipts, job monitoring, and verified artifact return. The extraction keeps that reusable pattern and removes Aureon-specific production behavior.

## Kept

- Clifton auth as an optional adapter.
- Generic SSH alias support.
- Conservative SSH options for non-interactive operation.
- `rsync --partial` transfer behavior.
- Slurm submission through `sbatch --parsable`.
- Slurm status through `squeue` and `sacct`.
- Local receipts for checks and submissions.
- SHA-256 manifests and verification for returned artifacts.
- No destructive remote cleanup.

## Removed

- Aureon API URLs, credentials, tenants, shards, and catalogue state.
- pgvector import and authority logic.
- Production read-only mirror capture.
- Four-gate governance evaluation.
- Domain-specific evidence bundle formats.
- Hard-coded Hetzner, Isambard project, scratch, and account details.
- Any real operational evidence.

## Why This Is Worth Packaging

The individual primitives are common: SSH, rsync, Slurm, `squeue`, `sacct`, and checksums. The useful contribution is the operational shape:

```text
portable controller -> pluggable auth -> Slurm execution -> resumable artifact return -> verifiable receipt
```

For Bristol/Isambard, the strongest positioning is not "a Hetzner bridge." It is "a small audited controller pattern for short-lived-auth Slurm access that works from any suitably configured host."

## Before Public Release

- Confirm copyright ownership and preferred license with the relevant owner.
- Replace example hostnames with site-approved examples if Isambard wants to publish it.
- Add signed manifests if authenticity, not just integrity, is required.
- Add a real remote integration test that can run on a test Slurm account.
- Decide whether the repository should live under an Isambard, BristolRSE, or personal organization.
