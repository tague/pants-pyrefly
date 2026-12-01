# Security policy

## Supported versions

Security fixes go into the latest release only, shipped as a new patch or minor release. Older
releases don't get backports, so upgrade to the latest `pants-pyrefly` from PyPI to pick up a fix.

## Reporting a vulnerability

Please report it privately, through
[GitHub's private vulnerability reporting](https://github.com/tague/pants-pyrefly/security/advisories/new),
not in a public issue, pull request, or discussion.

Include what you can of:

- the `pants-pyrefly`, Pants, and Pyrefly versions;
- what an attacker can do, and what they need to control to do it;
- steps or a minimal project that reproduce it.

The report stays private between you and the maintainer while a fix is prepared. Once a fixed release
is on PyPI, the advisory is published with credit to you, unless you'd rather not be named.

## Scope

In scope is this plugin's own code and its published wheel and sdist. That includes how it
downloads and verifies the Pyrefly binary (each pinned release is checked against a sha256 digest
and size), the files and configuration it generates, and the processes it runs.

Report these upstream instead:

- **Pyrefly itself** (the type checker binary): [facebook/pyrefly](https://github.com/facebook/pyrefly/security).
- **Pants itself**: [pantsbuild/pants](https://github.com/pantsbuild/pants/security).

The wheel has no runtime dependencies. Advisories in this repository's development lockfiles are
found by the nightly OSV scan, and the ones that can't be fixed yet (usually versions Pants itself
pins) are listed with a reason in [`osv-scanner.toml`](osv-scanner.toml). Those don't need a
private report.
