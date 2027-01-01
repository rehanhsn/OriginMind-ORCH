# OriginMind website

The [globe](https://originmind-orch.rehanhasan-ai.workers.dev/) opens seven
ideas about agent teamwork. The [quick start](https://originmind-orch.rehanhasan-ai.workers.dev/package)
pairs two scripted experiments with a repair example that runs real tests.
The [review lab](lab.html) lets visitors edit a hint. All pages use static HTML, CSS and JavaScript with no build step.

The package page and lab use `python -m originmind` with the published
wheel. When a new version ships, verify the public install before updating
the PyPI link, install command, release links and lab replay commands.

## Preview the site

Open `index.html` directly, or copy only `index.html`, `lab.html`, `package.html`, `start.html` and
`assets/` into an empty preview directory. From that directory run
`python -m http.server 8000 --bind 127.0.0.1` and open
[localhost](http://127.0.0.1:8000/). This keeps local configuration and
working files out of the preview. Copy buttons need clipboard access.
Commands remain selectable without JavaScript.

## Which Worker gets each production build?

Both sites use the same files. Each Cloudflare production build on `main`
selects its own target in [wrangler.jsonc](wrangler.jsonc).

| Worker | Deploy command in Workers Builds |
| --- | --- |
| `originmind-orch` | `npx --yes wrangler@4.177.0 deploy --env ""` |
| `originmind` | `npx --yes wrangler@4.177.0 deploy --env secondary` |

The empty string selects the top-level settings explicitly. The secondary
environment changes only the Worker name. If Wrangler warns about a name
mismatch, check the deploy command for that Worker before renaming anything.
To try either command without publishing, append `--dry-run` in a clean
checkout. Check that both builds use the same Wrangler version.

## How do I check a branch before it goes live?

Both Workers use the same Preview command in Cloudflare Builds.

    npx --yes cf@1.4.0 previews deploy .

The [Cloudflare CLI](https://developers.cloudflare.com/cf/projects/) deploys
the static directory as a branch preview. The pinned version keeps both
builds consistent. The production commands above still use Wrangler.
Check the preview URL and build log for each Worker before merging.

Keep [.assetsignore](.assetsignore) at the site root. It limits the upload
to the four HTML pages and the public files in `assets/`. Run
`python tools/check_site.py` before pushing. Then check both Workers Builds
on the pull request and open the preview links to try the home page,
`/package` and `/lab`.

## Update the lab

Run `python tools/lab_data.py` after changing the paired experiments. The saved
routes come from Python. For custom drafts the browser mirrors the wording
rules for these nine tasks in `assets/js/ui/wording.js`. With Node.js on PATH,
`python tools/check_site.py` also compares the browser rules with Python
on presets and custom drafts. Node.js is only needed for this test. Preview F5, F11 and F12 on desktop and mobile.

## Update a lesson

- Edit the seven entries and chapter references in `assets/js/content/features.js`.
  The globe and panel navigation live in `assets/js/globe/`.
- Keep the release links in `assets/js/globe/atlas.js` and `package.html` aligned
  with the version visitors install. The Field Guide index follows main.
- Edit the examples in `package.html` and clipboard behavior in `assets/js/ui/package.js`.
  The package page shares the globe's typography, logo and theme switch.
  Keep `start.html` as a redirect for old bookmarks. Styles live in `assets/css/`.
- Run `python tools/check_site.py` from the checkout to compare the displayed
  drafts, revisions, scores and budget rows with the Python experiments.
  Check the globe, feature search and quick start on a narrow screen too.

## After merging

Check the production deployment for `main`. Open the globe, follow a lesson
and try the quick start on the public site. Website updates do not change
previously published Python packages or release tags.
