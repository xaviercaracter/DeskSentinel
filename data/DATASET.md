# Dataset

**Source:** [`zefang-liu/phishing-email-dataset`](https://huggingface.co/datasets/zefang-liu/phishing-email-dataset)
on the Hugging Face Hub, pinned to revision `34085a032c123ca237f314a01a67909cdea35e34`.
It's a copy of the Kaggle "Phishing Email Detection" dataset by Cyber Cop
(<https://www.kaggle.com/datasets/subhajournal/phishingemails>).

**License:** LGPL-3.0, per the dataset card.

**Contents:** one CSV with 18,650 rows. Each row has an email body (`Email Text`) and a label
(`Email Type`: `Safe Email` or `Phishing Email`). There are no headers, so the header parser
tool doesn't get exercised by this data.

## Cleaning and splits

`python -m desksentinel.data` does the following:

1. Drops rows with empty text.
2. Collapses whitespace and removes exact duplicates, compared case-insensitively. That removes
   about 1.1k repeats, which would otherwise leak between train and test.
3. Drops any text that appears under both labels.
4. Makes a stratified 80/10/10 train/val/test split with seed 42.

Row counts and sha256 hashes for each split are in `split_manifest.json`. The split files
themselves (`data/splits/`) are gitignored. Training only touches train and val. The test split
is held out for `eval/evaluate_classifier.py`, and it isn't used for tuning.

## Handling suspicious messages

- This is a public dataset, and none of the messages came from a real inbox.
- Eval reports only include excerpts that have gone through `eval/sanitize.py`. That step redacts
  URLs, email addresses, phone numbers and long digit runs, then truncates the text.
- Links in these emails should never be opened. Nothing in the pipeline fetches URLs; the URL
  tool only parses strings.
