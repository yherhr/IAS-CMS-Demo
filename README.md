# IAS CMS Demo

A test project for the client-editable static site workflow: a Python generator, Sveltia CMS at `/admin`, and an automatic rebuild on every save. It uses dummy content for a drone inspection business.

**Preview:** https://yherhr.github.io/IAS-CMS-Demo/
**Editor:** https://yherhr.github.io/IAS-CMS-Demo/admin/

## How it works

```
Editor (/admin, Sveltia CMS)
   │  Save = a git commit to content/*.yml or content/*/*.md
   ▼
GitHub repo (main)
   │  push triggers .github/workflows/deploy.yml (or Cloudflare Pages)
   ▼
python gen/build.py  →  dist/  →  live site (~1 minute)
```

| Path | What it is |
|---|---|
| `content/settings.yml` | Business name, phone, email, quote button text, Web3Forms key, draft flag |
| `content/pages/` | Home (YAML), About (Markdown), Contact (YAML) |
| `content/services/*.md` | One file per service. Adding one creates its page, nav entry, sitemap entry and quote-form option |
| `content/industries/*.md` | One file per industry |
| `static/` | CSS, JS, favicons, `admin/` (the CMS), `uploads/` (photos added in the editor) |
| `gen/build.py` | The generator. All internal links are depth-relative, so it works at a domain root, under a GitHub Pages sub-path, and opened locally |

## Run it locally

```
pip install -r requirements.txt
python gen/build.py
python -m http.server -d dist 8000
```

## Signing in to the editor

| Method | Who it's for | Setup |
|---|---|---|
| **Personal access token** | You, for testing | GitHub → Settings → Developer settings → Fine-grained tokens. Repository access: this repo only. Permissions: **Contents: Read and write** (add **Pull requests: Read and write** only if you turn on the editorial workflow). Then use **Sign In with Token** on `/admin`. |
| **Local repository** | You, offline | Open `/admin` from a local server in Chrome or Edge and choose **Work with Local Repository**. Nothing gets committed until you push. |
| **GitHub sign-in (OAuth)** | Clients | Deploy [sveltia-cms-auth](https://github.com/sveltia/sveltia-cms-auth) to Cloudflare Workers, register the GitHub App as described in that repo, then set `base_url` in `static/admin/config.yml` to the Worker URL. The client needs a free GitHub account with **Write** access to the repo. |

## Moving to Cloudflare Pages (production)

Workers & Pages → Create → Pages → Connect to Git → this repo.

- Framework preset: **None**
- Build command: `pip install -r requirements.txt && python gen/build.py`
- Build output directory: `dist`
- Environment variable: `SITE_URL` = `https://clientdomain.com.au` (for canonicals and the sitemap)

An apex domain (`clientdomain.com.au`) on Cloudflare Pages needs the domain's nameservers on Cloudflare. Recreate **every** existing DNS record first (MX, SPF, DKIM and DMARC especially) so the client's email keeps working, then switch the nameservers.

When it goes live, set `draft: false` (Site settings → Hide site from Google) and update `site_url` and `display_url` in `static/admin/config.yml`.

## Standing rules this build follows

- No emoji. All icons are inline SVG.
- Depth-relative links and asset paths. A self-contained `404.html` that works out its own base path.
- Favicon set: SVG, ICO, 96 px and Apple touch icon.
- No file-upload inputs on the public site. The quote form is text only (uploads exist only inside the CMS).
- CSS and JS are content-hashed (`?v=`), so long cache lifetimes can never pin stale files.
- `draft: true` emits `noindex` and a disallow-all `robots.txt`.
