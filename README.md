# slurm-bridge

`slurm-bridge` is a provider-neutral command line bridge for SSH-accessible Slurm clusters.

It provides one small CLI for the common controller-to-cluster tasks around a Slurm job:

- check SSH access and remote Slurm tooling,
- transfer files with `rsync`,
- submit jobs with `sbatch`,
- query jobs with `squeue` and `sacct`,
- pull outputs back,
- write local receipts,
- create and verify SHA-256 manifests.

The controller can be any machine that is allowed to reach the cluster login node over SSH: a workstation, lab server, cloud VM, CI runner, or shared automation host. Slurm still schedules the work, and the cluster login node remains the entry point.

`slurm-bridge` is developed by Andy Storrs and Helix Intelligence Ltd.


```text
controller host -> auth adapter -> SSH/rsync -> Slurm cluster -> output pullback + receipt
```

## Basic Flow

Copy an example config and set the cluster login host and remote working directory:

```bash
cp examples/generic.toml bridge.toml
```

Then use the same config for checking access, transferring files, submitting work, checking status, and pulling outputs back:

```bash
slurm-bridge doctor --config bridge.toml --receipt
slurm-bridge sync --config bridge.toml examples/ '$SCRATCH/slurm-bridge/'
slurm-bridge submit --config bridge.toml hello_slurm.sbatch
slurm-bridge status --config bridge.toml 1234567
slurm-bridge pull --config bridge.toml '$SCRATCH/slurm-bridge/slurm-bridge-hello-1234567.out' ./runs/
```

## What It Does

- Checks local SSH/rsync tooling and remote Slurm availability.
- Supports Clifton certificate auth as a first-class adapter for sites that use short-lived SSH certificates.
- Syncs files to a remote working directory without deleting remote data.
- Submits Slurm jobs through `sbatch`.
- Watches status with `squeue` and `sacct`.
- Pulls outputs back with `rsync --partial`.
- Creates and verifies SHA-256 manifests for returned output files.
- Writes local receipts for doctor checks and job submissions.

## What It Is Not

This repository deliberately avoids application-specific workflows, credentials, site-private account details, and hard-coded project paths.

Keep those details in your own project repository or deployment automation. `slurm-bridge` should stay small enough for cluster administrators and research software engineers to audit quickly.

## Requirements

- Python 3.11 or newer.
- `ssh` for remote commands.
- `rsync` for file transfer.
- A configured SSH alias or hostname for the Slurm login node.
- `clifton`, only if your site uses Clifton-managed SSH certificates.

## Install

Install directly from GitHub:

```bash
python -m pip install git+https://github.com/Helix-Intelligence-Ltd/slurm-bridge.git
```

Or install for local development:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -e .
```

## Basic Commands

All commands use the same `bridge.toml` config, so the login host, remote working directory, auth mode, and transfer options stay in one place.

| Command | Purpose |
| --- | --- |
| `slurm-bridge doctor --config bridge.toml --receipt` | Check local tools, SSH access, and remote Slurm commands. |
| `slurm-bridge sync --config bridge.toml LOCAL REMOTE` | Copy a local file or directory to the cluster with `rsync --partial`. |
| `slurm-bridge submit --config bridge.toml SCRIPT` | Submit a remote Slurm script from the configured working directory. |
| `slurm-bridge status --config bridge.toml JOB_ID` | Query `squeue` and `sacct` for a job. |
| `slurm-bridge pull --config bridge.toml REMOTE LOCAL` | Pull outputs back from the cluster. |
| `slurm-bridge manifest DIR --output manifest.json` | Record SHA-256 hashes for a local output directory. |
| `slurm-bridge verify DIR manifest.json` | Verify a directory against a recorded manifest. |

## Clifton Authentication

For clusters that use Clifton-managed SSH certificates, start from:

```bash
cp examples/clifton.toml bridge.toml
```

Then authenticate:

```bash
slurm-bridge auth --config bridge.toml
slurm-bridge doctor --config bridge.toml --receipt
```

The Clifton adapter can optionally create an Ed25519 key if `create_key = true` is set in the config. By default it expects you to provide or create the identity yourself, because key creation policy is site-specific.

## Safety Defaults

`slurm-bridge` avoids destructive remote operations. It does not run remote cleanup, `rm`, or overwrite policy decisions on your behalf. It uses `rsync --partial` by default so interrupted transfers can resume.

Checksums prove that files match the recorded manifest. They do not prove who produced the files. A future release may add signed manifests through Sigstore, SSH signing, or in-toto statements.

## Documentation

- `docs/DESIGN_NOTES.md` explains the project scope and design choices.
- `docs/SITE_ADOPTION.md` gives maintainers a short review checklist.
- `CONTRIBUTING.md` explains the preferred contribution scope.
- `SECURITY.md` gives basic reporting and operator guidance.

## License

`slurm-bridge` is released under the MIT License.

Copyright (c) 2026 Helix Intelligence Ltd.

## Status

This is an early public alpha. It is ready for local testing and site review, but it should be exercised on a non-production Slurm account before being adopted for regular workloads.
