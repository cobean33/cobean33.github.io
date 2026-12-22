# Design file

Read this before changing the site. Update it when a decision changes.

## Idea
The headline states the problem LabTrace studies: the record and the shelf disagree. The table beside it shows one
invented count with its difference, cause and history.

## Rules
- One filled button per view, for the main action. Everything else uses the quiet outlined style.
- Real product screenshots only. No stock photos, invented testimonials, logos or numbers.
- No gradients, scroll animations, emoji or rows of matching cards.
- Say who did what. The code was written by an AI assistant from Coby's specification.
- No email address, phone number or street address.

## Type and color
Atkinson Hyperlegible Next and Mono, served from `fonts/`. The family is drawn so that 0 and O, or 1 and l, cannot be
confused, which suits labels and lot numbers. Mono is for measured values and code.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--page` | `#fff` | `#0f1a28` | Background |
| `--ink` | `#14263d` | `#e8eef4` | Text |
| `--muted` | `#4a5b70` | `#aebccb` | Secondary text |
| `--act` | `#0d7f76` | `#4fd0c0` | Main button, focus, progress |
| `--bad` | `#b3261e` | `#ffaaa2` | Errors and differences |

## Security
- Static files only: no server code, login, database, cookies or third-party scripts.
- A Content Security Policy on every page allows only this site's own files, and blocks inline scripts.
- Scripts never insert HTML, so typed text and link labels cannot run as code.
- GitHub Pages cannot set response headers, so clickjacking protection (`frame-ancestors`) is not available.

## Reference sites
None chosen yet. Add links here with a note on what to borrow from each.

## Before every publish
1. `python tools/check.py` rebuilds search and checks links, alt text, metadata and private data.
2. Take screenshots at 1440, 390 and 320 pixels in both themes, and compare them with the previous version.
3. Update the date in each footer and in `sitemap.xml`.
