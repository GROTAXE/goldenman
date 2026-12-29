# Security policy

## Scope

Report unsafe device selection, unintended writes or deletion, integrity-check failures, unsafe permissions and privilege-boundary issues. Avoid testing destructive scenarios on valuable disks or the only copy of a backup.

GOLDENMAN resolves commands used for privilege elevation, raw disk reads and installation to absolute paths under trusted system directories. The resolved binary and checked directory components must be owned by root and protected from group and other writes. Root sessions restrict command lookup to trusted directories in the script's own process environment. Regular-user diagnostic output lists the selected Coreutils paths and privileged disk helpers.

Run the utility as a regular Linux user. Only authorize expected privileged raw disk reads. The installer uses administrator privileges to install a verified local executable. Use trusted backup storage; images are not encrypted and metadata may reveal host details. A checksum is not a digital signature. Do not publish real images, manifests, operation logs, settings, credentials, device IDs or private paths.

## Reporting

Use the repository's private vulnerability reporting feature if enabled. If it is unavailable, ask the maintainer for a private channel without disclosing exploit details or personal data in a public issue. Include the public version, a redacted reproducible scenario, observed impact and relevant environment details. Do not attach real backup images or secrets.

## Limitations

Live imaging is not an application-consistent snapshot. Restore and bootability have not been physically verified. File and mount checks reduce risk but do not protect against every concurrent or privileged modification. The lock is scoped to the application state directory. Multi-file deletion is not atomic. Keep independent backups.
