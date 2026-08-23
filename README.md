# slurm-bridge

`slurm-bridge` is a small, provider-neutral command line bridge for using a persistent controller machine with an SSH-accessible Slurm cluster.

The controller can be a workstation, university login box, cloud VM, CI runner, or any Linux host that can run `ssh` and `rsync`.

The useful idea is:

```text
controller host -> auth adapter -> SSH/rsync -> Slurm cluster -> artifact pullback + receipt
```

## What It Does

- Checks local SSH/rsync tooling and remote Slurm availability.
- Supports Clifton certificate auth as a first-class adapter for sites that use short-lived SSH certificates.
- Syncs files to a remote working directory without deleting remote data.
- Submits Slurm jobs through `sbatch`.
- Watches status with `squeue` and `sacct`.
- Pulls artifacts back with `rsync --partial`.
- Creates and verifies SHA-256 manifests for returned evidence or result bundles.
- Writes local receipts for doctor checks and job submissions.

## What It Deliberately Leaves Out

This repository deliberately avoids application-specific workflows, credentials, site-private account details, and hard-coded project paths.

Keep those details in your own project repository or deployment automation. `slurm-bridge` should stay small enough for cluster administrators and research software engineers to audit quickly.

## Install For Development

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

## Quick Start

Copy one of the example configs:

```bash
cp examples/generic.toml bridge.toml
```

Check your local and remote setup:

```bash
slurm-bridge doctor --config bridge.toml --receipt
```

Create a manifest for a local directory:

```bash
slurm-bridge manifest outputs --output outputs/manifest.json
slurm-bridge verify outputs outputs/manifest.json
```

Sync a local directory to the cluster:

```bash
slurm-bridge sync --config bridge.toml ./work/ '$SCRATCH/slurm-bridge/work/'
```

Submit a Slurm script that already exists on the remote cluster:

```bash
slurm-bridge submit --config bridge.toml examples/hello_slurm.sbatch
```

Check a job:

```bash
slurm-bridge status --config bridge.toml 1234567
```

Pull artifacts back:

```bash
slurm-bridge pull --config bridge.toml '$SCRATCH/slurm-bridge/runs/run-001/' ./runs/run-001/
```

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
- `docs/ROADMAP.md` outlines possible next steps.

## Status

This is an early public alpha. It is ready for local testing and site review, but it should be exercised on a non-production Slurm account before being adopted for regular workloads.
