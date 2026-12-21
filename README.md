# chengffei.github.io

Home page for Felix's free, open-source Mac apps and browser extensions: https://chengffei.github.io/ (Chinese: `/zh/`).

- Mac apps with their own sites: [Clip](https://github.com/chengffei/clip), [Leaf](https://github.com/chengffei/leaf), [Nib](https://github.com/chengffei/nib), [Uptick](https://github.com/chengffei/uptick), [Rill](https://github.com/chengffei/rill), [Winnow](https://github.com/chengffei/winnow), [Shanhai](https://github.com/chengffei/shanhai)
- Chrome extensions: [Spool](https://chengffei.github.io/spool/) (site in this repo), [Lodestone](https://github.com/chengffei/chrome-extensions/tree/main/lodestone)
- Other: [kindle-kit](https://github.com/chengffei/kindle-kit)

The home page (`index.html`, `zh/index.html`) and `llms.txt` are generated: `python3 scripts/home_build.py` reads each app's description and version from its own site (the sibling repos under `~/01_Lab/personal/`) and recent releases from GitHub (cached in `scripts/home-data.json`; `--offline` uses the cache). Run it after an app site changes or an app ships.

The Spool site (`spool/`) is hand-written in English and Simplified Chinese; `python3 scripts/spool_build.py` generates the other six languages from `scripts/spool-i18n/`.

Also serves `robots.txt`, the root sitemap, `llms.txt` and `404.html`. App sites live in each app's own repo and are listed in `robots.txt`.
