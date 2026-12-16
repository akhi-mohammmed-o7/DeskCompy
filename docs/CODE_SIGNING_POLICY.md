# DeskCompy code signing policy

DeskCompy is a free, open-source Windows desktop companion. Its source code is
released under the MIT License. This policy describes how DeskCompy binaries
are built and how signing is handled.

## Scope of signed artifacts

The only artifacts intended for signing are:

- `DeskCompy-Setup.exe`, the installer built from `installer/DeskCompy.iss`.
- `DeskCompy.exe`, the main application built by `deskcompy.spec`.

Both are built from the public repository by `.github/workflows/release.yml` on
GitHub-hosted Windows runners. The portable ZIP is created from the same
verified build. Third-party DLLs, Python runtime files, Qt files, and other
bundled components are not signed with the DeskCompy certificate.

## Current status

DeskCompy 1.6.2 and earlier releases are currently unsigned. No certificate
is bundled in the repository. Signing will be enabled only after an approved
signing provider is connected to the release workflow.

## Maintainer and approver roles

- Maintainer: builds releases, reviews changes, and prepares signing requests.
- Reviewer: checks release changes before approval.
- Signing approver: approves each signing request manually.

The project requires multi-factor authentication on GitHub and on the signing
provider account. Each release requires manual approval before signing.

## How users verify a build

Until signing is available, users should:

1. Download DeskCompy only from the official GitHub Releases page or the
   official project website.
2. Check the SHA-256 hash with `Get-FileHash` and compare it with
   `SHA256SUMS.txt`.
3. After signing is enabled, check the Authenticode signature with
   `Get-AuthenticodeSignature` and confirm the signer and timestamp.

Free code signing provided by SignPath.io, certificate by SignPath Foundation.
EOF