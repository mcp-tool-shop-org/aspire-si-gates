# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.8.x   | Yes       |
| Earlier | No        |

Only the latest minor release receives security updates.

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/mcp-tool-shop-org/aspire-si-gates/security/advisories/new) on this repository, or by email to [64996768+mcp-tool-shop@users.noreply.github.com](mailto:64996768+mcp-tool-shop@users.noreply.github.com) (`rnd@mcptoolshop.com`).

Please include:
- Type of vulnerability and affected component or file
- Minimal proof-of-concept or step-by-step instructions to reproduce
- Potential impact and any suggested remediation

### Response & Disclosure Timeline

- **Initial acknowledgment:** within 48 hours
- **Triage & assessment:** within 7 days
- **Coordinated disclosure / fix target:** within 90 days

## What This Package Touches

- **Reads:** the data rows passed to it, and the JSONL file (plus optional `.models.jsonl` sidecar) given to `load` / `load_models`.
- **Does not touch:** the network, other files, environment variables, or subprocesses. No telemetry.
- **Dependencies:** none at runtime; it is standard-library Python.

## Threat Model

The gates parse untrusted JSON rows and run regular-expression checks over their text. The risks are a crafted row that causes excessive backtracking (ReDoS), crashes validation with an unhandled exception instead of `DataError`, or bypasses a gate when it should be refused. The package never executes row content.
