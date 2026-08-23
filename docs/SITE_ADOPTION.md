# Site Adoption Guide

This guide is for HPC sites, research groups, or infrastructure teams evaluating `slurm-bridge`.

## Short Pitch

`slurm-bridge` provides a small, auditable pattern for submitting Slurm jobs from any suitably configured controller host, including hosts that rely on short-lived SSH certificates.

It is not tied to a cloud provider, university, or cluster. The controller only needs the standard client tools required by the configured workflow.

## Review Questions

Site maintainers should review:

- Whether the auth adapter follows local security practice.
- Whether the example `examples/clifton.toml` matches local public guidance.
- Whether key creation should remain disabled by default.
- Whether site-specific profiles should live in this repo or in local documentation.
- Whether the MIT licence is acceptable for local contribution and reuse.

## Suggested Repository Scope

Keep the public release focused on:

- `auth`
- `doctor`
- `sync`
- `submit`
- `status`
- `pull`
- `manifest`
- `verify`

Do not add domain-specific application workflows until the bridge itself is simple and trusted.

## Local Validation Checklist

- Confirm any site-specific example values are approved for public documentation.
- Run the test suite on Linux.
- Run `slurm-bridge doctor` against a test Slurm account.
- Submit `examples/hello_slurm.sbatch` on a test account.
- Pull the resulting output and verify a manifest.
