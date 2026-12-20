# Team guides

Plain-language guides for the HERworld team (not for developers). Share the PDF; edit the Markdown.

| Guide | PDF | Source |
|---|---|---|
| How to use the team area (admin and pilot dashboard) | [ADMIN_HOW_TO.pdf](ADMIN_HOW_TO.pdf) | [ADMIN_HOW_TO.md](ADMIN_HOW_TO.md) |

## Updating a guide

1. Edit the `.md` file (it also reads well on GitHub).
2. Rebuild the PDF from the repository root:

   ```bash
   pip install markdown        # once; only needed for the guides
   python team-guides/build_pdf.py
   ```

3. Commit the `.md` and the `.pdf` together so they never disagree.

Screenshots are in `images/`. They were taken on a local copy filled with **demo** accounts
(names ending in "(demo)", `@example.org` addresses): never use real participants' data in a screenshot.
When the admin changes (new menu item, renamed action), update the guide in the same pull request.
