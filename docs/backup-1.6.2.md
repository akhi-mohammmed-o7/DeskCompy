# DeskCompy 1.6.2 — Pre-change Backup Record

Created before any modification for the 1.6.2 release-readiness work.

## Backup location

- `C:/Users/mohda/AI-Projects/DeskCompy-1.6.2-backup-20261215-194009/`

## What was backed up

- Full working tree and `.git` directory, as a single compressed archive.
- A manifest of key files and release artifacts with sizes and SHA-256 hashes.
- The current Git status summary, branch, and HEAD recorded in the manifest.

## Backup archive

- `working-tree-and-git.tar.gz`
- Size: 529,797,527 bytes
- SHA-256: `3BECBB96846849FA1C4931EE972974E86B0A4CD9590C20273893BA13F97DDCF9`

## Verified key artifacts and files

- `rc/DeskCompy-1.6.2-unsigned/DeskCompy-Portable.zip`
  - 35,582,450 bytes
  - SHA-256: `0A210523E4678DDA6CA8AF02089AF9F6C608A3BC098F40927E5CE960534B8DC1`
- `rc/DeskCompy-1.6.2-unsigned/DeskCompy-Setup.exe`
  - 26,027,480 bytes
  - SHA-256: `361776EC30344704F6D3A04EA14FC639B0A816EB6D524AB46E8C16131DF7D610`
- `rc/DeskCompy-1.6.2-unsigned/SHA256SUMS.txt`
  - 175 bytes
  - SHA-256: `2FFC478B85C27BE6E2A3CE880A6FE13E7461B795E8A4B4398B10F70AA8440887`
  - Contents:
    - `361776EC30344704F6D3A04EA14FC639B0A816EB6D524AB46E8C16131DF7D610  DeskCompy-Setup.exe`
    - `0A210523E4678DDA6CA8AF02089AF9F6C608A3BC098F40927E5CE960534B8DC1  DeskCompy-Portable.zip`
- `dist/DeskCompy/DeskCompy.exe`
  - 2,286,054 bytes
  - SHA-256: `275742E47CC84D1493DA25DBC638F2C8E29843CDC52E443A2F66DC2A5F20771D`
- `deskcompy.spec`
  - 2,881 bytes
  - SHA-256: `F762F4CB25A262DF5A297EFBD7BDD2245AF260867A76A7DC8E969002BB3CEA25`
- `installer/DeskCompy.iss`
  - 2,125 bytes
  - SHA-256: `4CDC7B304AB628546F5B00FC3E5559612AD11C5600A29FBADB27241CE41D200C`

## Manifest file

- `backup-manifest.txt` in the backup directory contains the full manifest and the recorded Git status.

## Verification result

Independent re-check passed:
- Backup archive exists and its size and SHA-256 match the manifest.
- All key files in the manifest still match the current repository files.
- The release artifacts in `rc/DeskCompy-1.6.2-unsigned/` still match the recorded hashes and the contents of `SHA256SUMS.txt`.

## Branch and HEAD at backup time

- Branch: `main`
- HEAD: `4d5fe2679515527e43a1dcfc9d25bc62df7aaf61`

## Important note

This backup preserves the existing 1.6.2 work before further preparation. It is a safety copy, not a published release. The release artifacts in `rc/DeskCompy-1.6.2-unsigned/` are intentionally left untouched.
