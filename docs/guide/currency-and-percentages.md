# Currency and percentages

Level: Green Belt
Kind: Method
Runs as: `suite_transforms: strip_currency`
Source checked: yes

## What it is

Reading a column written as money or percentages, such as "$1,234.50" or "12%", as numbers,
1234.5 and 12, by removing its `$`, `,` and `%`.

## When the Toolbox runs or proposes it

prepare proposes it as part of the column's type, only when every value present reads as a
number once those characters are removed; the change lists the characters it removes. In
prepare the column itself is then read as numbers (the column cache reads it that way): no
second column is made beside it. Anything stranger, such as "1.234,50" or "USD 12", is a
Cleaning script's job.

## What it assumes, and how the Toolbox checks

That the column holds one currency, or percentages all on the same scale: "12%" becomes 12, not
0.12. Each number is read into a 64-bit float, which gives back any number of up to 15 digits
(leading zeros aside) as it was written, so money keeps its cents.

## Its effect size, and how to read it

None of its own: the column is read in the units it was written in, dollars or percentage
points, and every effect size measured on it is given in those units.

## What it can't tell you

Which currency a value is in, or whether a percentage was out of 100 or 1.

## Going further

Each value is read by Python's own `float` after the characters are removed, since pandas 2.2
can misread a long number's last digit. Outside prepare's cast, `strip_currency` makes the same
numbers as a new column, `<column>_number`, beside the text.

## Sources

- Python's tutorial, "Floating-Point Arithmetic: Issues and Limitations",
  docs.python.org/3/tutorial/floatingpoint.html: Python's float is an IEEE 754 64-bit float of
  53 bits' precision, and a decimal written in is read to the closest such float.
- Wikipedia, "Double-precision floating-point format",
  en.wikipedia.org/wiki/Double-precision_floating-point_format: section "IEEE 754
  double-precision binary floating-point format: binary64", a decimal of at most 15 digits,
  leading zeros aside, comes back unchanged from a 64-bit float.
