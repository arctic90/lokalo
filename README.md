# lokalo

**Lokalo** builds fast, good-looking websites for local businesses (cafes, salons, workshops, bakeries). This repository is the site generator behind the Lokalo marketing site: one Polish source page, a translation table and a build script that emits four fully static language versions (PL / EN / DE / FR) plus the lead-form endpoint.

Live site: https://lokalo.earlyedge.cc

## What is inside

| Path | What |
|---|---|
| `generator/index.html` | Single-page source (Polish): hero with a GSAP/Lenis scroll story, "street of concepts", pricing, FAQ, contact form. |
| `generator/i18n.py` | Translation pairs and per-language variables. The build fails if Polish text is left on a foreign page or a pair is missing. |
| `generator/build.py` | `python3 build.py` -> `site/`, `python3 build.py --preview` -> `site_preview/`. |
| `generator/vendor/` | Self-hosted fonts (SIL OFL) and Lenis. GSAP / ScrollTrigger are not bundled: the generated pages load them from the jsDelivr CDN (`GSAP_CDN` in `build.py`). |
| `lead-api/app.py` | 60-line Flask endpoint for the contact form: honeypot, consent check, per-IP rate limit, hashed IPs, SQLite storage, no e-mail sending. |

## Run it

```bash
cd generator && python3 build.py          # standalone build -> ../site
python3 -m http.server -d ../site 8000    # open http://localhost:8000/en/
pip install flask && python3 ../lead-api/app.py   # optional lead endpoint
```

Contact details in `generator/index.html` and `build.py` are placeholders (`hello@example.com`, a dummy WhatsApp number): replace them with your own. If you also provide an `old/` directory with the SEO heads and legal pages of an earlier site version, the build uses them; without it you get the standalone version.

## How it is built with Grok Bot / AI agents

The site was designed and coded with AI agents on Grok Bot, iterating on preview builds (`--preview`). The same agents wrote the four translations and the leftover-Polish check. Deploys use a backup-then-sync script with a rollback path.

## License

MIT, see `LICENSE`. Third-party assets are listed in `THIRD_PARTY.md`.
