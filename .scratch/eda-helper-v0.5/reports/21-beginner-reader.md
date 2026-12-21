## Ticket 21 beginner read

I found three stops in the internal docstrings, listed most costly first. The public API wording was unchanged. I used the existing synthetic effects notebook and Report for context.

1. **Stuck** — `eda_helper/units.py:76` — “`part_codes` holds each event's Split part in code order, -1 for a row left out.” I expected one code per event in event order. “In code order” made me wonder whether to sort the rows. I had to check the code to learn that 0, 1 and 2 mean Training, Validation and Confirmation, respectively.
2. **A reread** — `eda_helper/clean_dataset.py:158–159` — “Each row's code (-1 for missing) and each code's value, for matching Unit keys across datasets.” I wondered whether code 0 in two datasets already meant the same order. Each dataset has its own codes. The match uses their values.
3. **A moment** — `eda_helper/units.py:122–123` — “`graph_names`: the graph's names used for columns made from Node events, by Proposal column name”. I had to work out which name to look up. An example such as `{"pick: last weight": "weight"}` would show the direction.

### Claims beyond the evidence

Ticket 21 changed no Report or Statistics guide sentences.
