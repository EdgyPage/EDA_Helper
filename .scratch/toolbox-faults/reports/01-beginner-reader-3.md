# Beginner reader, round 3: eta squared as an Idea

Read the guide entries and the CHANGES.md bullet changed when `effect_sizes.eta_squared` was
removed (no step reported it once the correlation ratio took omega squared): eta-squared.md,
now an Idea, omega-squared.md, bootstrap-interval.md (its worked example now epsilon squared)
and "Share intervals centred on their estimates." Re-ran the worked example: every number
matches. Advisory.

## Verdict

The Idea framing works; omega squared and the bootstrap entry read cleanly. Two stops needed a
reread, three a moment; nothing stuck.

## Stops, and what changed for each

1. eta-squared.md's assumptions spoke of bootstrapping and refusing for a measure the entry
   says no step reports. Changed: "When omega squared or the correlation ratio shows it ...";
   "Both refuse groups that hold no spread within them."
2. eta-squared.md called the correlation ratio "eta squared less" chance, but it is a square
   root, and shows the square root of the interval. Changed: omega squared is eta squared less
   chance; the correlation ratio is its square root and shows the square root of its interval.
3. bootstrap-interval.md's epsilon squared 0.062 looked like a copy of eta squared's 0.062
   (0.0619 against 0.0620), and the mechanism spoke of means, where epsilon squared reads
   ranks. Changed: "(for epsilon squared, its mean rank)", and epsilon squared named "the
   share of the ranks' spread between the groups".
4. "not epsilon squared's own" pointed at a bias epsilon-squared.md never named. Changed: that
   entry says it is not corrected for chance, reads about (k - 1) / (n - 1) where the groups
   differ by chance alone, and runs high with many small groups.
5. "Runs as: an Idea" reads like a placeholder. Kept: it is the template's line for every
   Idea.
6. CHANGES.md's "in the correlation ratio" left Describe unclear. Changed: "in Describe's and
   Explore's correlation ratio".

## Claims more than its numbers

- "as if the groups made it" was cause wording. Changed to "as if it went with the groups".
