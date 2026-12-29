# Changelog

## [0.1.2] — GNU trust bootstrap (GM-COMPAT-002)

- Bootstrap trust using the distribution’s GNU find at `/usr/bin/find` before probing standard or GNU-prefixed `stat` and `readlink` in fixed system directories. Validate root ownership, permissions and symlink hops before running a candidate.
- Report bootstrap failures directly. The installer checks `cmp` from diffutils after trust is established.

## [0.1.1] — GNU Coreutils coexistence (GM-COMPAT-001)

- Resolve each GNU Coreutils 8.24+ command individually, including Ubuntu's `gnu`-prefixed programs and mixed GNU/uutils setups.
- Use validated absolute paths for privileged disk reads and installation commands.
- Report the default implementation, selected GNU versions, resolution mode and executable paths in dependency and build diagnostics.

For an existing installation, run the dependency check from the extracted v0.1.1 release before replacing the current executable. See the [upgrade instructions](docs/USAGE.md#upgrade-an-existing-installation).

## [0.1.0] — Initial public release

- Full-device RAW + GZIP imaging with integrity checks and SHA-256 checksums.
- Storage browser, source and destination validation, and persistent destination selection.
- Snapshot library, metadata, verification and confirmed deletion.
- Live backup monitoring and retro-inspired terminal interface.
- Single-file Bash distribution and local installer with rollback support.

See [README](README.md) for features and [usage guide](docs/USAGE.md#recovery-and-limitations) for current limitations.
