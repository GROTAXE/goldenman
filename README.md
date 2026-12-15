# GOLDENMAN

![GOLDENMAN — Golden Image Manager](assets/banner.png)

**Golden Image Manager — lightweight Linux system imaging and backup management.**

[![Version](https://img.shields.io/badge/version-0.1.0-orange)](CHANGELOG.md) [![Platform](https://img.shields.io/badge/platform-Linux-555555)](#compatibility) [![Language](https://img.shields.io/badge/language-Bash-555555)](#compatibility)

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

Download and extract the release, or clone the repository. From its root directory, review the files and run:

```sh
sha256sum -c SHA256SUMS
bash install.sh --check
bash install.sh
```

Launch as your regular user:

```sh
goldenman
```

The installer checks dependencies and installs to `/usr/local/bin/goldenman`. See the [usage guide](docs/USAGE.md) for dependencies, updates and manual installation.

## Quick Start

1. Mount a separate physical backup drive and prepare a private writable directory with enough free space.
2. Launch GOLDENMAN and choose **Create Golden Image**.
3. Select the destination, confirm the intended source disk and review all safety checks.
4. Allow imaging and verification to complete. Inspect the result in **Snapshot Library**.

## Compatibility

- Linux, Bash 4.4+, GNU coreutils 8.24+ and compatible standard Linux utilities.
- Physical imaging demonstrated during development on Ubuntu 24.04 LTS / RISC-V64 (Orange Pi RV2). Other Linux platforms have not been comprehensively qualified.
- Local terminals and SSH sessions with a PTY; `pv` and `tput` are optional.

## Documentation

- [Usage guide](docs/USAGE.md) — installation, storage, image format and recovery considerations.
- [Security and limitations](SECURITY.md) — safe operation and vulnerability reporting.
- [Changelog](CHANGELOG.md) — public release history.

**Important:** v0.1.0 creates and manages disk images; built-in restore is not included. Live imaging does not guarantee filesystem or database consistency, and physical recovery and bootability have not been verified. Images are not encrypted. See the [usage guide](docs/USAGE.md#recovery-and-limitations) before relying on an image for recovery.

## License

See [LICENSE](LICENSE).

---

**GROTAXE · SYSTEM UTILITIES**
