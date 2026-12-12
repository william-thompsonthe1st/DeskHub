# Security policy

DeskHub is an early prototype. Security fixes are considered for the current default branch; no older releases have a separate support commitment.

## Reporting a vulnerability

Please do not publish details or working exploits in a public issue. If the repository's Security tab offers **Report a vulnerability**, use that private reporting feature. If it is unavailable, contact the repository owner privately through an available channel before disclosing details. Include the affected version or commit, reproduction steps, impact, and any suggested fix. Do not include passwords or tokens.

Private vulnerability reporting depends on repository settings and may need to be enabled by the owner. This policy does not itself enable it or promise a response deadline.

## Deployment notes

The Windows companion retrieves weather and aviation data over HTTPS and reads LibreHardwareMonitor locally. Keep the monitor's web server restricted to trusted clients. `config.json` is Git-ignored; review files for sensitive information before publishing. Aviation data is for display and is not a flight briefing.
