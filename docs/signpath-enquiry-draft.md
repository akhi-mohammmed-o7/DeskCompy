# SignPath Foundation — Eligibility Enquiry Draft

**Status: prepared, not sent.**

This draft is for owner review only. It has not been submitted, sent, or posted anywhere.
Do not send until the owner has reviewed and approved the final wording.

---

Recipient: support@signpath.io
Subject: OSS free code-signing eligibility enquiry — DeskCompy

Source: https://about.signpath.io/support (SignPath Support page, section "Use for first interactions or single requests")

Note: This address also appears on the SignPath Terms page, but there it is listed for policy-violation reports. The SignPath Support page documents it as the address for first interactions or single requests. This enquiry is an open-source eligibility enquiry for the SignPath Foundation free signing programme.

Before sending, the opening sentence should explicitly say this is an open-source eligibility enquiry for the SignPath Foundation free signing programme and ask SignPath to redirect it if another team handles applications.

---

Hello SignPath Foundation team,

I'm the maintainer of DeskCompy, an open-source Windows desktop companion application. I'm writing to enquire about eligibility for the SignPath Foundation's free open-source code-signing programme. If another team handles these enquiries, I'd appreciate it if you could redirect my message to the appropriate contact.

**Project details**

- Repository: https://github.com/akhi-mohammmed-o7/DeskCompy
- Website: https://akhi-mohammmed-o7.github.io/DeskCompy/
- Project licence: MIT
- Current release under preparation: DeskCompy 1.6.2
- Distribution: Windows installer (EXE) and portable ZIP, available free of charge.

Before applying, I would appreciate clarification on a few licensing and technical eligibility questions.

**1. PyQt6 licensing**

Our Windows application bundles PyQt6. The installed PyQt6 wheel metadata identifies GPL-3.0-only, while Riverbank also offers a commercial licence.

Would this commercial dual-licensing arrangement make DeskCompy ineligible under the requirement that all components use OSI-approved licences without commercial dual-licensing?

**2. Qt licensing**

The application also bundles PyQt6-Qt6 and Qt libraries. Their upstream licensing includes LGPLv3, GPLv3 and commercial licensing options.

Does this create an additional eligibility issue, even if we fulfil the applicable open-source distribution obligations?

**3. Signing scope**

Would it be acceptable for SignPath to sign only our own project binaries, specifically:

- `DeskCompy.exe`
- `DeskCompy-Setup.exe`

while including unsigned upstream dependencies such as Qt, Python and PyWinRT DLLs in the application package?

We would not attempt to sign third-party binaries using the project's signing identity.

**4. Compliance requirements**

Our current distribution needs a final review of third-party licence notices and applicable GPL/LGPL obligations.

Would you recommend completing this compliance work before applying, and are there particular documentation or notice requirements you expect us to satisfy?

**5. Build metadata and signing policy**

We have identified that our executable needs consistent PE version/product metadata and that the repository and website need a formal Code signing policy.

Should these changes be completed before applying, or can they be addressed after an initial eligibility review?

**6. Maintainer and approval structure**

DeskCompy is currently maintained by an individual developer.

Can a solo-maintained project satisfy your author, reviewer and approver role requirements? If so, what separation of responsibilities or review procedure would you expect?

We understand that the SignPath Foundation certificate identifies SignPath Foundation as the publisher, and that each release requires manual signing approval.

We have not yet applied, activated any signing workflow, or purchased a certificate. We would like to establish eligibility and the required compliance steps first.

Thank you for your time. I appreciate any guidance you can provide.

Best regards,

DeskCompy Maintainer
