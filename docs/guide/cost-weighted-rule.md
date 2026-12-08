# The cost-weighted rule

Level: Green Belt
Kind: Method
Runs as: `error_costs.decisions_from_costs`
Source checked: yes

## What it is

A rule for deciding which class to act on when different decisions have different costs.
For each possible decision, multiply the model's chance of each actual class by the cost
of that outcome and add the products. The rule chooses the decision with the lowest sum.
For example, in a three-class routing task a routine shipment might be the most likely
outcome. The rule can still choose inspection if a missed urgent shipment is costly enough.

## When the Toolbox runs or proposes it

Use this method for a class or ordered Target with calibrated class chances and costs in
`objective.costs`. The same calculation works for ordered classes such as low, medium and
high. The cost of getting the order wrong depends on the costs you enter.

## What it assumes, and how the Toolbox checks

Use chances that agree with the observed frequencies of the classes. If the chances are
off, the rule can favor the wrong decision. Use one set of business units for the cost
matrix. If a cell names a cost column, its value comes from the row being decided.

## Its effect size, and how to read it

The Toolbox compares two mean costs per row. One uses the cost-weighted decisions and
one uses the most likely class for each row. In each case, the cost recorded for a row comes
from its observed class and the decision taken. The intervals draw whole Units with
replacement and keep all rows of each selected Unit together.

## What it can't tell you

The comparison measures gains or losses under the costs you entered. It cannot show whether
taking a different action would change a row's actual outcome.

## Sources

- Charles Elkan, “The Foundations of Cost-Sensitive Learning”, IJCAI 2001,
  ijcai.org/Proceedings/01/IJCAI-2001-k.pdf, section 1, derives the smallest expected cost
  rule by combining conditional class probabilities with the costs for each decision.
