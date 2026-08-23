# Contributing

Thanks for taking a look at `slurm-bridge`.

This project aims to stay small, auditable, and useful across Slurm sites. Contributions should keep that shape in mind.

## Good First Contributions

- Improve documentation for standard SSH or Clifton-backed clusters.
- Add tests for command construction, config parsing, or manifest verification.
- Improve error messages where a failed SSH, rsync, or Slurm command is hard to diagnose.
- Add optional site profiles that contain only public, non-sensitive values.

## Scope

Please avoid adding application-specific workflows, credentials, private hostnames, account names, or remote cleanup policies.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests
```
