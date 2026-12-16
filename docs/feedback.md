# Feedback & Support (DeskCompy 1.6.2)

The buddy menu and tray menu have a **Feedback & Support…** entry. It opens a
small dialog that lists each feedback option, says where it goes, and only
opens a destination when you choose it. DeskCompy never submits anything by
itself.

## Options

| Option | Destination | Notes |
| --- | --- | --- |
| Report a bug | Public GitHub issue form `.github/ISSUE_TEMPLATE/bug_report.yml` | Asks for title, DeskCompy version, Windows version, feature, expected/actual behaviour, steps, reproducibility, optional error text. |
| Suggest a feature | Public GitHub issue form `.github/ISSUE_TEMPLATE/feature_request.yml` | Asks for a title, the problem, the proposed solution, optional context. |
| Complaint or general feedback | Public GitHub issue form `.github/ISSUE_TEMPLATE/general_feedback.yml` | Asks for a category, description, optional improvement ideas. |
| Private feedback | Project owner's verified contact address (`mailto:`) | Enabled only when the owner sets a verified address. No address is invented. |
| View existing feedback | GitHub Discussions | Open-ended suggestions and community replies. |

The dialog also has **Copy app info (version and OS only)**. This copies only
the DeskCompy version and Windows version to your clipboard for you to paste
somewhere if you want. Nothing is sent, and nothing else is copied.

## Privacy and consent

- The dialog explains that DeskCompy sends nothing and attaches nothing.
- Public options open GitHub in your default browser. You see the form and
  decide what to write before submitting.
- Private feedback opens your own email app with a fixed subject line only;
  no body and no diagnostics are filled in.
- DeskCompy never attaches files, screenshots, song titles or artist names,
  logs, usernames, home paths, device identifiers or your settings.
- If a destination is unavailable (no browser, private feedback not
  configured, Discussions not enabled), the dialog says so and does not
  pretend it worked.

## Owner setup still required

1. **GitHub Discussions**: enable it in the repository settings
   (Settings → Features → Discussions) so the "View existing feedback" link
   opens a real page. It is not enabled by this local preparation work, and
   the dialog text says the page may not open until it is.
2. **Private feedback**: choose a verified project contact address and set it
   in `feedback.py`:

   ```python
   PRIVATE_FEEDBACK_EMAIL = "verified-address@example.org"
   ```

   While it is empty, the private option is shown as "not set up" and is
   disabled. Do not set a guessed or personal address without deciding it is
   the project's public contact address.
3. **Issue forms**: the three YAML forms and `config.yml` are in
   `.github/ISSUE_TEMPLATE/`. GitHub reads them from the repository once they
   are committed and pushed; until then they are local files only.

No API keys, tokens or hosted form accounts are used.
