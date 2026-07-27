# Noise Floor Post - Squarespace to GitHub Pages

This project creates a static archival copy of `https://www.noisefloorpost.com` and prepares it for free hosting on GitHub Pages.

## Intended result

- Preserve the existing Noise Floor Post website
- Download first-party pages, images, CSS, JavaScript, fonts, and other required assets
- Rewrite links so the site works without Squarespace
- Check for missing assets and broken internal links
- Publish automatically with GitHub Pages
- Keep `noisefloorpost.com` as the custom domain
- Allow the Squarespace subscription to be canceled after verification

## Important

Do not cancel Squarespace until:

1. The static copy has been reviewed on desktop and mobile.
2. The GitHub Pages URL works.
3. The custom domain works over HTTPS.
4. Email DNS records have been preserved.
5. All important images and downloadable files are present.

The domain and email may be managed separately from Squarespace hosting. Changing website DNS must not accidentally remove MX, SPF, DKIM, or DMARC records.

## Requirements

- macOS, Linux, or Windows with Python 3.11+
- Git
- A GitHub account
- Access to the DNS settings for `noisefloorpost.com`

## Set up

```bash
cd noisefloor-static-migration
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Build the static copy

```bash
python scripts/mirror_site.py
```

The generated website will be placed in:

```text
site/
```

## Preview locally

```bash
python -m http.server 8080 --directory site
```

Open:

```text
http://localhost:8080
```

## Validate

```bash
python scripts/validate_site.py
```

A report will be written to:

```text
reports/validation.json
```

## Deploy to GitHub Pages

1. Create a new public GitHub repository, such as `noisefloorpost-archive`.
2. Push this project to the repository.
3. In GitHub, open **Settings > Pages**.
4. Set **Source** to **GitHub Actions**.
5. Push to the `main` branch.
6. The included workflow will publish the contents of `site/`.

## Custom domain

The file `site/CNAME` contains:

```text
www.noisefloorpost.com
```

After GitHub Pages is successfully deployed, configure the domain according to the current GitHub Pages custom-domain instructions.

Before changing DNS, export or screenshot every existing DNS record. Preserve all email-related records exactly.

Common configuration:

- `www` CNAME points to `<github-username>.github.io`
- Apex domain uses GitHub Pages A records or redirects to `www`

Verify the current values in GitHub's documentation rather than copying old IP addresses from a tutorial.

## Recommended archival banner

Because Noise Floor Post is no longer operating, consider adding a small notice such as:

> Noise Floor Post is no longer operating. This site is maintained as an archive of our work.

Codex can add this after the first faithful mirror has been captured.

## Suggested Codex workflow

Ask Codex:

```text
Read AGENTS.md and README.md. Run the site mirror and validation scripts. Fix any missing assets, broken internal links, Squarespace-only dependencies, mobile layout problems, and browser console errors. Preserve the visual appearance and content of the live site. Do not change DNS or delete anything from Squarespace.
```
