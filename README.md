# GOLDENMAN

![GOLDENMAN — Golden Image Manager](assets/banner.png)

**Golden Image Manager — lightweight Linux system imaging and backup management.**

[![Version](https://img.shields.io/badge/version-0.1.2-orange)](CHANGELOG.md) [![Platform](https://img.shields.io/badge/platform-Linux-555555)](#compatibility) [![Language](https://img.shields.io/badge/language-Bash-555555)](#compatibility)

[Why GOLDENMAN?](#why-goldenman) · [Features](#features) · [Installation](#installation) · [Quick Start](#quick-start) · [Compatibility](#compatibility) · [Documentation](#documentation)

## Why GOLDENMAN?

Rebuilding a configured Linux system after a storage failure, unsuccessful update or system migration can cost hours of work. GOLDENMAN helps preserve the selected system disk as a compressed, verifiable image, including its partitions, operating system, installed software, configuration and data stored on that disk.

It brings disk detection, storage safety checks, imaging, verification and backup management into a single retro-inspired terminal interface — useful for Linux servers, homelabs and single-board computers. No graphical desktop is required.

## Features

| Feature | Description |
| --- | --- |
| System imaging | Full-device RAW images with GZIP compression (`.img.gz`). |
| Storage management | Mounted-media browser, capacity and permission checks, destination selection. |
| Safety checks | Source identification, separate physical destination checks and explicit confirmation. |
| Integrity verification | GZIP integrity, exact RAW byte count at creation and SHA-256 checksums. |
| Snapshot library | Browse, sort, inspect, verify and delete saved images. |
| Live monitor | Track active backup jobs, progress, speed and archive size. |
| Lightweight interface | Single Bash executable, retro 8-bit terminal theme and persistent destination selection. |

## Installation

Download and extract the [latest release ZIP](https://github.com/GROTAXE/goldenman/releases/latest), or clone the repository. From its root directory, review the files and run:

```sh
sha256sum -c SHA256SUMS
bash install.sh --check
bash install.sh
```

Launch as your regular user:

```sh
goldenman
```

The installer checks dependencies and installs to `/usr/local/bin/goldenman`. On Ubuntu 26.04 with uutils as the default, install the `gnu-coreutils` package if the GNU commands are missing. GOLDENMAN finds the `gnu`-prefixed commands automatically. See the [usage guide](docs/USAGE.md#requirements) for package commands and the [upgrade instructions](docs/USAGE.md#upgrade-an-existing-installation) if GOLDENMAN is already installed.

## Quick Start

1. Mount a separate physical backup drive and prepare a private writable directory with enough free space.
2. Launch GOLDENMAN and choose **Create Golden Image**.
3. Select the destination, confirm the intended source disk and review all safety checks.
4. Allow imaging and verification to complete. Inspect the result in **Snapshot Library**.

## Compatibility

- Linux, Bash 4.4+, GNU Coreutils 8.24+ and compatible standard Linux utilities. Standard and prefixed GNU executables can be used together. Run `goldenman --check-dependencies` or `goldenman --build-info` to see the selected versions and executable paths.
- Physical imaging was demonstrated with v0.1.0 on Ubuntu 24.04 LTS / RISC-V64 (Orange Pi RV2). The GNU Coreutils compatibility checks use simulated ARM64, RISC-V64 and AMD64 Linux layouts.
- Local terminals and SSH sessions with a PTY; `pv` and `tput` are optional.

## Documentation

- [Usage guide](docs/USAGE.md) — installation, storage, image format and recovery considerations.
- [Security and limitations](SECURITY.md) — safe operation and vulnerability reporting.
- [Changelog](CHANGELOG.md) — public release history.

**Important.** Live imaging does not guarantee filesystem or database consistency. Restore uses external tools, and physical recovery and bootability have not been verified. Store images securely because they contain unencrypted disk data. See the [usage guide](docs/USAGE.md#recovery-and-limitations) before relying on an image for recovery.

## License

See [LICENSE](LICENSE).

---

**GROTAXE · SYSTEM UTILITIES**
