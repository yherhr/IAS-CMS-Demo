# Inland Aerial Solutions: website draft preview

Watermarked design preview prepared by Max K Media for client review. Not for publication.

**Preview:** https://yherhr.github.io/IAS-CMS-Demo/

- `static/index.html` is the whole draft: a single file with six hash-routed pages, all images inlined.
- `gen/build.py` copies `static/` to `dist/`, and `.github/workflows/deploy.yml` publishes it to GitHub Pages on every push to `main`.
- `robots.txt` disallows everything, and the page carries `noindex`.

The earlier Sveltia CMS demo (generator, `content/`, `/admin`) is preserved in git history at commit `3ace0da`.
