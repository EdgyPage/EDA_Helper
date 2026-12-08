# Target encoding

Level: Black Belt
Kind: Method
Runs as: `encodings.target_encoding_of`
Source checked: yes

## What it is

Target encoding gives a category value a number based on the mean Target for that level.
For a delivery model, a route might get 28 minutes, the mean delivery time on that route
among the Training rows used to make the number.

## When the Toolbox runs or proposes it

The planned category catalog proposes target encoding in Explore's models step when a category
has more than 50 Training levels. Accept the Proposal to include it in the plain fit, which
uses the run's ordinary settings. The guided search can also try a Proposal you have yet to
answer. For k-nearest neighbours, naive Bayes and the linear SVM, the search can try target
encoding at 10 Training levels or more. A rejected Proposal stays out of both the plain fit and
the guided search.

## What it assumes, and how the Toolbox checks

The encoder uses Training rows with a finite Target. In the delivery example, a Unit can be
one customer. To encode a delivery, use the mean Target for its route after leaving out all of
that customer's Training deliveries, even if the customer also has deliveries in another part
of the Split. A customer absent from Training can use every eligible Training delivery on its
route. Missing category values have their own level.

If no eligible Training deliveries remain on the route, use the mean across all routes, still
leaving out that customer's Training deliveries. This is the fallback. For a customer absent
from Training who needs the fallback, every eligible Training delivery across routes can
contribute. If no eligible rows remain anywhere, the encoding is missing.

## Its effect size, and how to read it

There is no effect size of its own. The number is in the Target's units, such as minutes.
If the Target records an event as 1 and its absence as 0, the mean is the share of eligible
rows where the event occurred.

Support counts the distinct Training Units that contributed an eligible Target at the row's
level, with the row's own Unit left out. Two eligible deliveries from the same customer count
once toward support, and both enter the mean. A row that uses the fallback has zero support
at its level. A missing encoding also has zero support. The fallback count includes only
rows that received the fallback mean.

## What it can't tell you

A route with a higher mean delivery time may differ from other routes in several ways. Its
encoded value alone cannot explain the difference. A mean can vary widely when it draws on few
deliveries or when many deliveries come from only a few customers.

## Going further

This is called leave-one-Unit-out target encoding. Which Training rows can contribute to the
mean depends on the Unit of the row being encoded. Validation and Confirmation Targets stay
out of every encoding.

## Sources

- Pargent and colleagues (2022), sections 1.2 and 2.6–2.7, arxiv.org/html/2104.00629, describes
  encoding with Target means and keeping scored Targets out of the encoding fit.
