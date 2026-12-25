# constantnew.info

A news, image and video feed aggregator. It is a static site on GitHub Pages; a GitHub Action
refreshes the feeds about once an hour (GitHub may delay or skip runs). There is no server.

- `site/` is what gets published. `site/feeds.json` is the list of feeds.
- `scripts/fetch_feeds.py` writes each feed to `site/data/<id>.json`. If a feed fails, its last good copy stays.
- `scripts/data_branch.sh` keeps those copies on the `data` branch between runs.
- `.github/workflows/update.yml` runs it all and publishes the site.

## Change the feeds

Edit `site/feeds.json` and push to `main`. Each `id` must be unique. `icon` is a class in `site/css/sprite.min.css`.

## Check on the feeds

Each run's summary in the Actions tab lists the feeds that failed. The same details are published at
`data/status.json`. A run is marked failed when more than half of the feeds could not be updated.

## Run it locally

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python scripts/fetch_feeds.py
    python3 -m http.server 8000 --directory site

Then open http://localhost:8000.
