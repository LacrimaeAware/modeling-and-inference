# Build the portfolio

Requires Python 3.11 or later and Node.js 18 or later. From the repository root:

```sh
python -m pip install -r requirements.txt
python scripts/generate.py
python scripts/build.py
python scripts/check.py
node --check site/app.js
python -m http.server 4181 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:4181/. The generator creates figures and interactive examples from `data/`. The build renders the pages and README. During the build, `scripts/pixel_comparison.py` uses the saved RGB arrays to compute the nine pixel maps and the CSV to compare 36 brightness conditions. The check validates local links, data checksums and reported results against the saved measurements. Run `python scripts/brightness_summary.py` for the brightness error breakdown. These commands use archived model outputs. The repository does not include the original training and model-fitting pipelines for the archived studies.

The synthetic shortcut test is self-contained. With NumPy, scikit-learn and threadpoolctl installed, run `python scripts/shortcut_test.py` to print the 150 rows of counts. The saved file is `data/shortcut-flips.csv`. The comparison figures use the archived CSV files directly at build time.

Run `python scripts/trading_costs.py` to compute the two-rule example and the four paired simulation summaries from `data/trading-regret.csv`. The study plots the Gaussian expectations over 251 noise levels. The separate simulation summary uses the archived scores.

The presentation is plain HTML, CSS and JavaScript. Author pages in `site/`, figures in `scripts/generate.py`, and the repository front page in `README.md`. The generated `dist/` directory is ignored by Git. `python scripts/build.py --pages` also prepares `docs/` for GitHub Pages on the main branch.

Mathematics is typeset at build time with KaTeX 0.18.7, bundled in
`site/vendor/katex/` with its [MIT license](https://lacrimaeaware.github.io/modeling-and-inference/vendor/katex/LICENSE).
