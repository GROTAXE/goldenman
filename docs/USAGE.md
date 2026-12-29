# GOLDENMAN — Usage Guide

[Back to README](../README.md)

[Requirements](#requirements) · [Installation](#installation) · [Backup workflow](#backup-workflow) · [Image format](#image-format) · [Recovery and limitations](#recovery-and-limitations)

## Requirements

Linux with Bash 4.4+, GNU Coreutils 8.24+, util-linux, GNU findutils with `/usr/bin/find`, gzip, awk and sudo or doas for privileged disk reads from an ordinary account. The installer also uses `cmp` from diffutils. Optional tools include `pv` for transfer progress and `tput` for terminal display. Use a separately mounted physical backup disk with a writable directory.

On Debian or Ubuntu with GNU Coreutils as the default, install any missing packages with:

```sh
sudo apt install bash coreutils util-linux findutils diffutils gzip mawk sudo
```

On Ubuntu 26.04 with uutils as the default, install the [GNU Coreutils package](https://packages.ubuntu.com/en/resolute/gnu-coreutils) for the prefixed commands:

```sh
sudo apt install bash gnu-coreutils util-linux findutils diffutils gzip mawk sudo
```

Other distributions may use different package names. GOLDENMAN prefers compatible standard names for each utility, then tries `gnu`- and `g`-prefixed names. It searches `PATH` and common GNU tool directories such as `/usr/lib/gnu-coreutils/bin`. Privileged commands must resolve to trusted system paths. GNU and uutils can coexist with the system's existing command names and settings.

Both scripts establish trust through the distribution’s root-owned GNU `/usr/bin/find` before testing GNU `stat` and `readlink` in `/usr/bin` or `/bin`. Standard and GNU-prefixed names can be mixed. If bootstrap fails, check the named utility and the ownership and permissions of its executable path, parent directories and symlink targets. The installer reports `cmp` separately once that trust check passes.

## Installation

Extract the ZIP from [GitHub Releases](https://github.com/GROTAXE/goldenman/releases/latest). Open a terminal in the extracted directory, review the files and verify the checksums against a trusted copy of `SHA256SUMS` from the release. Checksums alone do not authenticate the publisher.

```sh
sha256sum -c SHA256SUMS
```

On Ubuntu with uutils, use `/usr/bin/gnusha256sum -c SHA256SUMS` to verify the files with GNU Coreutils. The installer selects its own GNU checksum tool.

### First installation

Run the dependency check before installing.

```sh
bash install.sh --check
bash install.sh
goldenman --version
```

The dependency check queries Linux device and mount metadata. It runs without installing packages or accessing raw disk contents. The installer recognizes an identical executable and refuses to replace a different file unless asked explicitly.

### Upgrade an existing installation

Check the extracted release before replacing the installed command. Once the check passes, wait for any active backup to finish and close all GOLDENMAN sessions.

```sh
bash install.sh --check
bash ./goldenman --build-info
```

Run the upgrade and check the installed version.

```sh
bash install.sh --replace
goldenman --version
goldenman --check-dependencies
```

The installer verifies the replacement and prints the path to its verified rollback copy. Run the new version as the same regular user to keep using your existing per-user settings.

### Check GNU Coreutils resolution

Run `goldenman --check-dependencies` to see which executables were selected, or `goldenman --build-info` to include build and tool details. The resolution mode describes the selected GNU executable names. `STANDARD` uses standard names, `PREFIXED` uses prefixed names and `MIXED` uses both. In each mode, check the selected version and command paths. If a required GNU tool is missing, install the applicable package from [Requirements](#requirements) and run the check again.

### Manual installation and removal

For manual installation, first ensure the destination does not contain an unrelated executable:

```sh
sudo /usr/bin/install -o root -g root -m 0755 goldenman /usr/local/bin/goldenman
```

For the manual command on Ubuntu with prefixed GNU tools, use `/usr/bin/gnuinstall`. The standard installer handles either layout automatically.

To uninstall, stop all GOLDENMAN sessions and verify that `/usr/local/bin/goldenman` contains this utility before removing it with administrator privileges. Backup images, rollback copies and per-user settings are not automatically deleted.

## Backup workflow

1. Mount the intended physical backup drive separately from the source disk. Allow enough space for the full RAW source plus compression overhead.
2. Prepare a private writable directory on that drive (mode `0700` on supporting filesystems). If the parent is administrator-owned, ask an administrator to create a dedicated folder owned by your account. Do not recursively change permissions on a whole drive.
3. Run `goldenman` as a regular user. Select **Create Golden Image** and choose the destination. The source defaults to the whole disk backing the root filesystem; manual source selection is offered when root topology is ambiguous or cannot be determined. If the automatically selected disk is not the intended source and no selection is offered, cancel the operation.
4. Review the source, destination and safety checks before confirming. Allow GZIP verification, exact RAW size checks, SHA-256 generation and final publication to complete. Do not disconnect the drive.
5. Use **Snapshot Library** to inspect and verify the result. For independent verification of a trusted checksum sidecar generated by GOLDENMAN, enter the backup directory and run `sha256sum -c` against that image's `.sha256` file. Verification may take time.

For SSH sessions, allocate a PTY (for example `ssh -t`) and preferably use a persistent terminal session such as tmux. A second session running GOLDENMAN under the same account can display **Live Monitor**. State is stored under `${XDG_STATE_HOME:-$HOME/.local/state}/grotaxe-goldenman` when the configured base is valid.

Useful commands:

```sh
goldenman --help
goldenman --check-dependencies
goldenman --build-info
goldenman --compact
goldenman --theme amber
NO_COLOR=1 goldenman
```

## Image format

Each published backup consists of `GOLDENMAN_*.img.gz`, its `.img.gz.sha256` and `.img.gz.manifest.txt` sidecars, and a matching `.log`. The archive contains the selected block device's RAW bytes compressed with GZIP. It is not a file-level or deduplicated backup. SHA-256 checks integrity; it does not authenticate or encrypt the image.

## Recovery and limitations

This version has no integrated restore engine. Images can be decompressed and written with external Linux disk imaging tools. A raw restore overwrites the target disk. Use a separate recovery environment, verify the archive, identify the entire target topology, ensure all target partitions and dependent devices are inactive, and ensure the target is at least as large in bytes with compatible logical sector geometry. Never restore onto the running root disk or the disk holding your only archive. Consult the recovery tool and board-specific boot documentation before writing.

For consistency, prefer offline imaging of a quiescent, unmounted source using suitable tooling. GOLDENMAN normally selects the running system's root disk and does not always offer manual source selection; do not assume that booting from a recovery medium makes GOLDENMAN image another disk. Live imaging is best effort and may capture inconsistent filesystems or databases. Only the selected disk is included; other disks, SPI flash, eMMC boot0/boot1 and RPMB are excluded. Firmware or bootloader data may require separate board-specific recovery procedures.

Images and sidecars may expose sensitive information including credentials and host metadata; GZIP does not encrypt. Use trusted storage with suitable access control and encryption if required. The in-app lock coordinates operations sharing the same application state directory, not every external process or user. Snapshot deletion is irreversible and multi-file deletion is not atomic. Keep independent copies of critical data.

Full-device imaging and independent checksum verification succeeded with v0.1.0 on physical RISC-V64 hardware during development. The v0.1.2 dependency, installer and device-detection checks used simulated ARM64, RISC-V64 and AMD64 Linux layouts. GNU `dd` and SHA-256 were also tested on temporary regular files. Physical testing of v0.1.2 and recovery boot testing remain outstanding. Archive integrity alone does not establish a bootable or application-consistent recovery.

See the [security policy](../SECURITY.md) for reporting and additional safety considerations.
