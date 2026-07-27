# Codex Instructions

## Project goal

Migrate `https://www.noisefloorpost.com` from Squarespace to a self-contained static website hosted with GitHub Pages.

## Source of truth

Until the migration is signed off, the live Squarespace site is the visual and content source of truth.

## Safety rules

- Never change DNS automatically.
- Never cancel, delete, or modify the Squarespace site.
- Never overwrite source assets without keeping a copy.
- Never remove email-related DNS records.
- Never publish secrets, cookies, tokens, account IDs, analytics credentials, or private data.
- Do not crawl unrelated external websites.
- Respect `robots.txt`.
- Restrict crawling to the configured site and required Squarespace CDN assets.
- Preserve semantic HTML and accessibility where practical.
- Use short hyphens, not em dashes, in newly written copy.

## Work sequence

1. Run `python scripts/mirror_site.py`.
2. Preview `site/` locally.
3. Compare it against the live site at desktop and mobile widths.
4. Run `python scripts/validate_site.py`.
5. Fix missing assets, broken links, browser errors, and layout problems.
6. Remove dependencies that require the Squarespace runtime when safe.
7. Preserve the site's visible wording and visual identity.
8. Add redirects only when needed.
9. Confirm `site/CNAME` is correct.
10. Deploy through the supplied GitHub Actions workflow.

## Completion criteria

- Homepage loads locally with no fatal browser-console errors.
- Images and fonts load from local files where reasonably possible.
- Navigation and contact links work.
- No internal links point to unavailable Squarespace administration URLs.
- No mixed-content errors.
- Responsive layout works at 390 px, 768 px, 1440 px, and 1920 px widths.
- Validation has no unresolved broken internal links.
- GitHub Pages deployment completes.
- Custom domain is verified only after the owner manually approves DNS changes.

## Expected project structure

```text
site/                  Generated static website
scripts/               Mirroring and validation tools
reports/               Validation reports
.github/workflows/     GitHub Pages deployment
```

## Editing approach

The first pass should be a faithful archival mirror, not a redesign. Improvements can be made after a working copy is preserved in Git.
