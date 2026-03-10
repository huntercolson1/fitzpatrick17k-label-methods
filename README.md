# Fitzpatrick17k Label Agreement Methods

This repo contains the calculations, outputs, and figure code I used for my post ["The Fitzpatrick Scale Wasn't Built for This"](https://huntercolson.dev/blog/the-fitzpatrick-scale-wasnt-built-for-this/).

I wanted the post to be inspectable, so this is the reproducible version of the work behind it. The analysis compares the two public consensus columns in `fitzpatrick17k.csv`, `fitzpatrick_scale` and `fitzpatrick_centaur`, and asks how much the apparent subgroup story changes depending on which labeling pipeline you use.

## What is in here

- `scripts/analyze_fitzpatrick17k.py` downloads the public CSV, computes the agreement metrics, writes the summary tables, and regenerates the SVG figures.
- `METHODS.md` explains the exact filtering rules, bucket definitions, and assumptions I used.
- `outputs/` contains the machine-readable summaries and tables the script produces.
- `figures/` contains the generated SVG charts.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/analyze_fitzpatrick17k.py
```

If `data/raw/fitzpatrick17k.csv` is missing, the script downloads it from the public Fitzpatrick17k repository and then writes the outputs locally.

## Main numbers reproduced here

- Comparable rows with both consensus labels known: `15,230`
- Exact agreement: `47.89%`
- Agreement within 1 Fitzpatrick step: `91.04%`
- Agreement within 2 Fitzpatrick steps: `98.44%`
- Unweighted Cohen's kappa: `0.351`
- Quadratic-weighted Cohen's kappa: `0.786`
- Same light / medium / dark bucket under both pipelines: `76.80%`
- Different bucket under the two pipelines: `23.20%`

## What this repo is not trying to do

I am not treating either public column as ground truth, and I am not trying to re-adjudicate the labels. This is a reproducibility repo for a narrow question: how much do the two exposed consensus pipelines agree, and what happens when those six Fitzpatrick categories are collapsed into the broader subgroup buckets fairness papers often report?
