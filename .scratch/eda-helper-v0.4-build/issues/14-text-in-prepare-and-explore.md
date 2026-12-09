# Text in prepare and explore

Type: task
Status: open
Blocked by: 03, 08

## What to build

D40 wired in:

- the rote feature catalog's text entries (characters, words, empty-or-missing on; the bag of
  words proposed; TF-IDF when named), so the Types form's "will get" column lists them;
- explore stops refusing free text as a Predictor and reads it only through its features;
- the leakage audit names the terms of a too-good text Predictor;
- explore's Report: the top terms for a yes/no Target (R11), under the privacy floor.

## Files

- eda_helper/features.py
- eda_helper/steps_prepare.py
- eda_helper/leakage.py
- explore's features and type-check modules and their Report section (from 01)
- tests for each

## Implements

D40 Q20 to Q22.

## Done when

- A synthetic run with a text Predictor fits its features and shows its top terms; no raw text appears in the Report, the Data packet or the Dashboard.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

