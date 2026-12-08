## Beginner reader

I read the eight public encoder docstrings and all six guide entries against the revised ticket. The target-encoding guide distinguishes level support, fallback and a missing result. Its delivery example also shows why two rows from one Unit contribute twice to the mean and once to support. I saw no claim that leave-one-Unit-out encoding changes which rows the model fits.

### Reading stops

- `docs/guide/target-encoding.md:24–27`, “after leaving out its entire Unit” and “A row from a new Unit can use all eligible Training rows.” **Reread.** I looked up Unit in `CONTEXT.md:251` and found the customer example later in the entry. Move that example to the first mention. Say that a customer absent from Training can use every eligible Training row at its route, and every eligible Training row across routes if it needs the fallback.
- `eda_helper/encodings.py:41`, “Give each row its Training Target mean with its own Unit left out.” **Reread.** This first line sounded like the overall mean. Name the category-level mean in the first line and point to the evidence helper for fallback and missing behavior.
- `eda_helper/encodings.py:33`, “offers target encoding at this width.” **Reread.** I expected the docstring to tell me when the helper returns true. Use “Training level count” and give both boundaries. The ordinary threshold is more than 50, and guided search can also try it at 10 or more for kNN, naive Bayes and the linear SVM.
- `docs/guide/target-encoding.md:17–20`, “plain fit” and “A rejected Proposal stays out of both fits.” **Moment.** I looked up plain fit in `CONTEXT.md:353`. This phrasing recurs in the length, prefix and threshold guides. A brief gloss that the plain fit uses the run’s ordinary settings would help. Use “both the plain fit and the guided search” so the search reads as a set of trials.
- `eda_helper/encodings.py:51`, “the mean across all remaining Training rows.” **Moment.** “Remaining” could mean rows with missing or infinite Targets return for the fallback. Carry “finite Targets” into this sentence. Naming `values`, `support` and `used_fallback` would also make the return object easier to use.
- `docs/guide/target-encoding.md:48–49`, “A mean based on a few deliveries can vary widely.” **Moment.** After the explanation of distinct Unit support, I expected the caution to mention customers as well as deliveries. A route can have many deliveries from very few customers.
- `docs/guide/identifier-prefix.md:29`, “The result is a category.” **Moment.** I read this as promising pandas categorical dtype. The helper returns a string Series whose values can be used as categories.

### Unsupported claims

The “When the Toolbox runs or proposes it” sections describe model integration in the present tense across all six entries. Ticket 08 implements the encoder helpers and hands model wiring to tickets 15 and 38. These statements describe the planned catalog. If the guides become visible before that wiring lands, readers could expect Proposals and model fits the Toolbox cannot yet produce.

I found no statistical overclaims in the six entries.

### Three costliest stops

1. Which Training rows a new Unit uses at a known category level.
2. Whether the target encoder’s first docstring line describes a level mean or an overall mean.
3. Which Training level counts make the threshold helper return true.
