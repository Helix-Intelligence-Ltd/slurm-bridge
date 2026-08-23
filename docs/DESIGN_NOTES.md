# Design Notes

`slurm-bridge` is intentionally small. It wraps existing, familiar HPC tools instead of introducing a service, daemon, scheduler replacement, or site-specific workflow engine.

The design goal is a simple and inspectable bridge:

```text
portable controller -> pluggable auth -> SSH/rsync -> Slurm -> artifact pullback -> local receipt
```

## Included

- Clifton auth as an optional adapter.
- Generic SSH alias support.
- Conservative SSH options for non-interactive operation.
- `rsync --partial` transfer behavior.
- Slurm submission through `sbatch --parsable`.
- Slurm status through `squeue` and `sacct`.
- Local receipts for checks and submissions.
- SHA-256 manifests and verification for returned artifacts.
- No destructive remote cleanup.

## Out Of Scope

- Long-running daemon processes.
- Scheduler replacement features.
- Application-specific pipelines.
- Site-private hostnames, accounts, credentials, or project paths.
- Remote cleanup policies.
- Authentication systems other than standard SSH and Clifton.
- Cryptographic signing of receipts or manifests.

## Why This Exists

The individual primitives are common: SSH, rsync, Slurm, `squeue`, `sacct`, and checksums. The useful contribution is the operational shape:

```text
portable controller -> pluggable auth -> Slurm execution -> resumable artifact return -> verifiable receipt
```

## Adoption Checklist

- Review the example config against your site's login and scratch directory guidance.
- Run `slurm-bridge doctor` against a non-production account.
- Submit `examples/hello_slurm.sbatch` on a test partition or queue.
- Pull the resulting output and verify a manifest.
- Add signed manifests if authenticity, not just integrity, is required.
- Add a real remote integration test for your site's Slurm environment.
