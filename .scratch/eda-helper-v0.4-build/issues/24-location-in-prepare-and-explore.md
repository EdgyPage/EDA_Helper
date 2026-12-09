# Location in prepare and explore

Type: task
Status: open
Blocked by: 03, 09, 14, 18

## What to build

D41 wired in: the catalog's location entries, so "will get" lists them; a paired
coordinate read only through its features; explore's Report draws both views (R12) and gives
the 1 km warning.

## Files

- eda_helper/features.py
- eda_helper/steps_prepare.py
- explore's features module and its Report section (from 01)
- tests for each

## Implements

D41 Q23 to Q25.

## Done when

- A synthetic run with paired coordinates and a `sites.csv` fits the features and draws the views; no raw coordinate appears in the Report, the Data packet or the Dashboard.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

