# Methods

This note spells out exactly what I did for the post so the numbers can be checked line by line.

## Data source

I used the public `fitzpatrick17k.csv` file from the Fitzpatrick17k repository:

- Source repo: `https://github.com/mattgroh/fitzpatrick17k`
- Raw CSV used by the script: `https://raw.githubusercontent.com/mattgroh/fitzpatrick17k/master/fitzpatrick17k.csv`

The script downloads the CSV only if it is not already present at `data/raw/fitzpatrick17k.csv`.

## Columns compared

I compared these two columns:

- `fitzpatrick_scale`
- `fitzpatrick_centaur`

In the post, I describe these as the public consensus columns associated with the Scale AI and Centaur Labs labeling pipelines. That interpretation follows the dataset repository naming and the accompanying papers, but I still avoid treating either column as a gold standard.

## Filtering

I ran the main analysis only on rows where both of the compared columns were known.

- Unknown labels are encoded as `-1`.
- Rows were kept only when `fitzpatrick_scale != -1` and `fitzpatrick_centaur != -1`.

This leaves `15,230` comparable images out of the full CSV.

## Metrics

From the filtered subset, I computed:

- exact agreement
- agreement within 1 Fitzpatrick step
- agreement within 2 Fitzpatrick steps
- unweighted Cohen's kappa
- quadratic-weighted Cohen's kappa
- a 6x6 confusion matrix

For the "within 1" and "within 2" metrics, I treated the Fitzpatrick categories as ordered integers from 1 to 6 and counted an image as an agreement if the absolute difference between the two labels was at most 1 or 2, respectively.

## Fairness-bucket collapse

To estimate how often an image would move between the kinds of coarse groups fairness analyses often use, I collapsed the six Fitzpatrick types into three buckets:

- light: I-II
- medium: III-IV
- dark: V-VI

I then counted:

- how many images stayed in the same bucket under both public columns
- how many moved to a different bucket
- the overall bucket distribution implied by each pipeline

## Generated outputs

The script writes these files:

- `outputs/summary.json`
- `outputs/summary.txt`
- `outputs/confusion_matrix.csv`
- `outputs/bucket_distribution.csv`
- `outputs/bucket_switches.csv`
- `figures/agreement-metrics.svg`
- `figures/consensus-confusion-matrix.svg`
- `figures/bucket-consistency.svg`
- `figures/representation-shift.svg`

## Scope and limitations

This is not a validation study. I am not claiming one column is correct and the other is wrong. I am only quantifying how much these two public consensus pipelines agree and how much subgroup membership can change when the six-step scale is collapsed into broader fairness buckets.
