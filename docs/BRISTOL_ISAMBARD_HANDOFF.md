# Bristol / Isambard Handoff

This project is a candidate community contribution extracted from a working controller-to-Isambard bridge.

## Short Pitch

`slurm-bridge` provides a small audited pattern for submitting Slurm jobs from any suitably configured controller host, including hosts that rely on short-lived Clifton SSH certificates.

It is not Hetzner-specific. Hetzner was only the original always-on controller machine.

## Initial Review Request

Ask the Isambard or Bristol RSE maintainers to review:

- Whether the Clifton adapter follows expected site practice.
- Whether the example `examples/isambard-clifton.toml` uses the right public host alias language.
- Whether key creation should remain disabled by default.
- Whether any site-specific profile should live in this repo or in Isambard documentation.
- Whether Apache-2.0 is acceptable, or whether they prefer MIT/BSD-3-Clause.

## Suggested Repository Scope

Keep the first public release focused on:

- `auth`
- `doctor`
- `sync`
- `submit`
- `status`
- `pull`
- `manifest`
- `verify`

Do not add domain-specific application workflows until the bridge itself is boring and trusted.

## Public Release Checklist

- Confirm copyright ownership.
- Confirm license.
- Replace placeholder hostnames if Bristol wants canonical examples.
- Run the test suite on Linux.
- Run `slurm-bridge doctor` against a non-production Slurm account.
- Submit `examples/hello_slurm.sbatch` on a test account.
- Pull the resulting output and verify a manifest.
