## Beginner-reader report

I read the Types form and Run plan wording alongside the catalog and the guide entries for date parts, missing indicators, and history.

| Where I stopped | What held me |
| --- | --- |
| `report_prepare.py:611–615`, “Explore makes them after the Split. Features marked on are offered by default where eligible.” | **A reread.** I first expected Explore to make every feature listed under “will get.” An example would help me read “on” correctly. A number’s missing indicator still needs enough missing values in Training. |
| `report_prepare.py:614–615`, “Add requests in your Run file for features marked when named.” | **Stuck.** I knew I had to name something, but I didn’t know where or what to enter. A pointer to `columns.features` would get me started. |
| `report_prepare.py:616–617`, “its proposed type, how much of it read as that type” | **A reread.** After changing a column’s type, I had to check which type the parsing percentage and the preview referred to. The table caption makes the distinction. Bringing it into the introduction would help. |
| `run_plan.py:763–767`, “Planned features” | **Stuck.** I couldn’t tell whether the number counted methods, source columns, or new model columns. The history guide helped me see why one lag-and-rolling-window request can add five columns. |
| `run_plan.py:764`, “Feature checks can leave out a planned column or propose additional features.” | **A reread.** I wondered whether proposals awaiting my decision were already included. I also couldn’t fully reconcile the number with the Types form because Grouping counts and history requests depend on roles rather than a column type alone. |

**Possible overclaim.** “Explore makes them after the Split” briefly reads as a guarantee. “Explore checks which features apply after the Split” would keep the preview conditional.

The three longest stops were figuring out what the plan counted, finding where to name a feature, and reconciling the Types form with the Run plan.
