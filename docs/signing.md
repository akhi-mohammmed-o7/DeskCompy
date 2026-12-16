# Windows code signing and SmartScreen (DeskCompy 1.6.2 investigation)

Status for this release candidate: **unsigned**. DeskCompy 1.6.2 was built and
packaged locally as an unsigned release candidate. No certificate exists yet,
no signing workflow is active, and no signing credentials are stored in the
repository. Nothing in this document claims that the build is signed.

## Why Windows warns

These are different mechanisms and one certificate does not remove them all:

- **Unknown publisher warning for unsigned files.** A downloaded `.exe`
  with no Authenticode signature has no publisher identity, so Windows shows
  "Windows protected your PC" with "Unknown publisher". This is the warning
  that a code-signing certificate addresses.
- **Microsoft Defender SmartScreen reputation.** Even after signing, a new
  certificate starts with little reputation. Warnings can continue until the
  file builds download reputation over time. Signing proves who published the
  file; it does not guarantee an instant clean verdict.
- **Smart App Control (Windows 11).** Smart App Control can block unsigned or
  low-reputation applications regardless of a signature. It is a separate
  user/device setting and may need the app to be re-evaluated over time.
- **Microsoft Defender malware detection.** A signature does not stop a
  false-positive malware detection, and malware detection is not fixed by
  signing alone.

Never ask users to disable SmartScreen, Smart App Control or Defender. The
honest guidance is in the README: verify the SHA-256 checksum, verify the
publisher signature once signing exists, and download only from the official
GitHub Releases page.

## SignPath Foundation — eligibility assessment

Official pages checked for this assessment: <https://signpath.org/>,
<https://signpath.org/terms>, <https://signpath.org/apply>,
<https://docs.signpath.io/signing-code>. Terms can change; re-check before
applying.

SignPath Foundation conditions (summary of the published terms): no malware or
potentially unwanted programs; an OSI-approved open-source license without
commercial dual-licensing for all components; no proprietary components
(especially from a maintainer); actively maintained; already released in the
form to be signed; functionality documented on the download page; and for a
certificate issued by SignPath Foundation, only the open-source project's own
builds are signed (SignPath vouches for the build origin and puts its
certificate on it).

| Requirement | DeskCompy | Verdict |
| --- | --- | --- |
| No malware / unwanted programs | Companion app, no telemetry. The only network request is the opt-in update check (one HTTPS GET to GitHub's public Releases API). | Satisfied |
| OSI-approved license without commercial dual-licensing for all components | The repository is MIT (`LICENSE`, no dual licensing). **But the distributed Windows build bundles PyQt6 / Qt 6, which are dual-licensed (GPL v3 or commercial) by Riverbank/Qt.** | **Uncertain / licensing issue** |
| No proprietary components | All in-repo source is public; dependencies are open source (PyQt6, pynput LGPL, psutil BSD, PyWinRT MIT, PyInstaller GPL-with-exception). No proprietary or maintainer-only binary. | Satisfied for repo code; see PyQt6 dual licensing above |
| Actively maintained | Releases v1.6.0 and v1.6.1 plus current development and CI. | Satisfied |
| Already released in the form to be signed | Public 1.6.0 / 1.6.1 GitHub Releases with `DeskCompy-Setup.exe`, `DeskCompy-Portable.zip`, `SHA256SUMS.txt`. | Satisfied |
| Functionality documented on download page | README and GitHub Pages site describe features and download. | Satisfied |
| Intended distribution supported | PyInstaller onedir + Inno Setup produce ordinary PE `.exe` files that SignPath can sign through its GitHub Actions integration or direct upload. | Supported |

### SignPath correspondence record

- Enquiry sent: yes — to `support@signpath.io`.
- Response received: yes — from SignPath (Phillip).
- Application submitted: no.
- Eligibility assessed: no — not yet determined.

This record was added after the initial preparation work. The enquiry draft used
for the message is in `docs/signpath-enquiry-draft.md`. The recipient route
(`support@signpath.io`) was verified against the SignPath Support page before
use.

What this record does **not** include: the exact content of the response from
Phillip, because that has not been provided for this documentation. If the owner
wants the project to keep a full record of the response, paste the relevant
SignPath statements here and keep the original message handy.

SignPath's stated application requirements (from the published terms and site,
as read during preparation):

- The project must not contain malware or unwanted programs.
- The project must use an OSI-approved open-source licence without commercial
  dual-licensing for all components.
- The project must not contain proprietary, non-open-source components.
- The project must be actively maintained and already released in the form to
  be signed.
- The project’s functionality must be documented on the download page.
- By default, only the project’s own source-built binaries are signed.
- For a certificate issued by SignPath Foundation, SignPath Foundation is the
  publisher.
- Code signing policy must be published on the project’s home/download pages,
  including the line “Free code signing provided by SignPath.io, certificate by
  SignPath Foundation”, team roles/members, and a privacy policy link/statement.
- MFA is required for SignPath and the source repository.
- Defined roles are required (Authors, Reviewers, Approvers), and each signing
  request needs manual approval.
- Verifiable build from source is required; for open-source projects, origin
  verification is required.
- Signed binaries must have Product Name and Product Version metadata set and
  enforced.

Eligibility is not yet assessed. The key open question remains PyQt6/Qt
dual-licensing. Do not treat any reply from SignPath as a final eligibility
determination until the owner has reviewed it. Do not submit an application
until the owner decides to do so.

### Potential licensing issues to resolve

1. **PyQt6 is GPL v3 or commercial.** DeskCompy's own code is MIT, but the
   binary bundles PyQt6 and Qt. Distributing that binary under MIT alone does
   not replace GPL/LGPL obligations for the bundled library. SignPath's
   "no commercial dual-licensing for all components" wording may be read to
   exclude PyQt6 (GPL/commercial dual licensing). This is the biggest open
   question for eligibility. Options for the owner: (a) ask SignPath during
   application how they treat a GPL/commercial dual-licensed third-party
   runtime; (b) confirm DeskCompy's GPL compliance for the distributed binary
   and document it (source availability, notices, licenses file); (c) consider
   PySide6 (LGPL v3) in a future release if SignPath requires it. No change is
   made here.
2. **Third-party DLLs** in the PyInstaller/Qt bundle are owned by their
   projects. Signing scope should be DeskCompy's own executable and installer
   (and optionally the uninstaller stub), not every third-party DLL. Doing so
   keeps origin verification meaningful.

### Exact application steps (owner action)

1. Re-read <https://signpath.org/terms> and confirm DeskCompy meets the
   maintenance/documentation conditions, and decide how to answer the PyQt6
   dual-licensing question.
2. Apply at <https://signpath.org/apply> with: repository URL
   (`https://github.com/akhi-mohammmed-o7/DeskCompy`), license (MIT), latest
   release link, a short description of the app, and the exact artifacts to
   sign: `DeskCompy.exe` (main app inside `dist/DeskCompy`),
   `DeskCompy-Setup.exe` (Inno Setup installer). Mention that builds come from
   GitHub Actions on tagged commits and that the app is Windows 10/11 x64.
3. Wait for approval. Do not claim signing in README/website until approval
   and a successful signed build exist.
4. After approval, create a SignPath project for the repository and request a
   signing policy for release signing.
5. Add repository secrets (owner only): `SIGNPATH_API_TOKEN` (CI build user
   token), plus non-secret configuration as repository variables:
   `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`,
   `SIGNPATH_SIGNING_POLICY_SLUG` (typically `release-signing`).
6. Activate the opt-in signing stage described below in a reviewed change.
7. Test with a release candidate build; verify with
   `Get-AuthenticodeSignature .\DeskCompy-Setup.exe` and confirm the signer
   and timestamp before publishing.

### Repository and workflow changes required after approval

Not made in 1.6.2 preparation because credentials/approval do not exist yet.
The intended opt-in design is:

- In `.github/workflows/release.yml`, after **Build application**
  (`pyinstaller`) and before **Build installer**, add a step that submits
  `dist/DeskCompy/DeskCompy.exe` to SignPath using
  `SignPath/github-action-submit-signing-request`, gated on repository
  secrets/variables actually being present (for example step env
  `SIGNPATH_API_TOKEN: ${{ secrets.SIGNPATH_API_TOKEN }}` and
  `if: env.SIGNPATH_API_TOKEN != ''`), so the current unsigned build path is
  unchanged until activation.
- After **Build installer** (`iscc`), submit `dist/DeskCompy-Setup.exe` for
  signing, then **verify signatures** (`Get-AuthenticodeSignature`) and fail
  the job if a signature is missing or invalid.
- Only after signing succeed: build the portable ZIP and `SHA256SUMS.txt`
  (checksums must cover the final, signed binaries).
- Keep the unsigned development build intact and labelled unsigned; never
  attach an unsigned artifact under a signed release name.

Signing order for this app: PyInstaller produces `dist/DeskCompy/` -> sign
`DeskCompy.exe` -> Inno Setup wraps it -> sign `DeskCompy-Setup.exe` (Inno
Setup's own uninstaller stub can be signed through Inno's `SignTool` directive
once a certificate or SignPath signing of the generated uninstaller is wired
in; it is unsigned in this RC) -> portable ZIP -> `SHA256SUMS.txt`.

No secrets, certificate passwords or keys may ever be committed, logged, or
printed in CI. No self-signed certificate may be presented as trusted.

## Alternative signing options (DeskCompy owner is in India)

Sources checked: Microsoft Learn (code-signing options, Artifact Signing
quickstart and FAQ, 2026), SignPath, and 2026 CA comparison pages. Prices and
country lists change; verify on official sites before paying.

| Option | Available to an India-based individual? | Approximate cost (verify) | Key storage | Notes |
| --- | --- | --- | --- | --- |
| SignPath Foundation | Open-source projects; eligibility question above (PyQt6 dual license) | Free (SignPath's name on the certificate) | SignPath HSM | Cheapest if eligible; no personal identity validation; SignPath vouches for build origin. Enquiry sent and response received; no application submitted yet. |
| Microsoft Artifact Signing (formerly Trusted Signing) — Public Trust | **No.** Public Trust is limited to organisations in the US, Canada, EU, UK, Australia, New Zealand, Japan, South Korea, Singapore, Switzerland, Norway, Israel; individual developers only in the US/Canada (Microsoft Learn, 2026). Private Trust exists but is not publicly trusted for distribution. | ~$9.99/month if eligible | Microsoft HSM | Not usable for DeskCompy today because India is not in the list |
| Certum Open Source code-signing certificate | Individuals with a public, non-commercial open-source project (India not excluded on Certum's shop pages) | From roughly €25–€49/year depending on promotion; verify | Card + reader or cloud (SimplySign) | Certificate subject prefixed "Open Source Developer"; cannot be used for commercial distribution; project must be identifiable publicly. Worth checking whether DeskCompy counts as non-commercial. |
| Traditional OV code-signing certificate (Certum, SSL.com, Sectigo, DigiCert, GlobalSign) | Worldwide; individual or organisation validation (identity checks apply) | Roughly $130–$300+/year in 2026 listings (e.g. SSL.com $129, Certum ~€209 cloud; Sectigo/DigiCert higher); hardware token/reader may be included or extra | FIPS 140-2/CC EAL4+ hardware token or cloud HSM (CA/B Forum rule) | Establishes a real publisher identity. DigiCert/GlobalSign/SSL.com/Certum ship to India; check local shipping and KYC documents. Best paid fallback if SignPath is unavailable. |
| EV code-signing certificate | Worldwide | Roughly $350–$400+/year | Hardware token / cloud HSM | **Not recommended just for SmartScreen.** Since 2024, EV no longer gives an instant SmartScreen bypass; reputation still builds. EV only matters if a specific partner/customer requires it. |
| Microsoft Store MSIX submission | Worldwide | Free: Microsoft re-signs MSIX sold through the Store; the Individual developer registration is currently free in the new onboarding flow (verified on Microsoft Learn, 2026) | Microsoft | Requires repackaging as MSIX and Store distribution. Store signing covers only the Store MSIX, not the GitHub EXE/ZIP. MSIX changes startup, update, uninstall and data-path behaviour (see `signing-feasibility.md`). Not done for 1.6.2. |
| Necessary Code Signing (Necessary Innovations AB, Sweden) | Established, widely used open-source projects accepted by human review | Free | Provider's shared certificate | Newer community programme; publisher shown is the provider, not the owner; acceptance not guaranteed. Ask whether DeskCompy qualifies before relying on it. |

Recommendation, no purchase made and no application submitted: first resolve
the PyQt6 licensing issue (see `THIRD_PARTY_NOTICES.md`). Then apply to
SignPath Foundation and ask how it treats a GPL/commercial dual-licensed
third-party runtime. If SignPath declines, evaluate the free Microsoft Store
MSIX channel (if the owner accepts the MSIX changes) or Necessary Code
Signing (if the project qualifies). Certum Open Source (listed from about €25
to €49/year depending on card/cloud option; verify current price) or a
traditional OV certificate is the paid fallback. EV is not worth the extra
cost for SmartScreen alone. Signing establishes a publisher identity, but
SmartScreen reputation can take time to build; it does not guarantee immediate
warning removal, and Smart App Control is separate.

## Verifying a build

- Signature (once signed): PowerShell
  `Get-AuthenticodeSignature .\DeskCompy-Setup.exe` should show `Valid` and the
  publisher; File Properties -> Digital Signatures lists the signer and
  timestamp.
- Integrity now: `Get-FileHash .\DeskCompy-Setup.exe -Algorithm SHA256` and
  compare with `SHA256SUMS.txt`.
- Official downloads: GitHub Releases page for
  `akhi-mohammmed-o7/DeskCompy` and the project website linked from it.
