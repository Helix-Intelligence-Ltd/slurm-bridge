# Security

Please do not open a public issue for vulnerabilities, private hostnames, account details, credentials, or sensitive cluster configuration.

Use GitHub private vulnerability reporting if it is enabled. If it is not enabled, contact the maintainers before sharing sensitive details publicly.

## Notes For Operators

- Review example configs before using them on your own site.
- Keep site-specific secrets outside this repository.
- Use a non-production Slurm account when evaluating the tool.
- Checksums verify file integrity, not producer identity.
- The Clifton adapter can create an SSH key only when explicitly configured or requested.
