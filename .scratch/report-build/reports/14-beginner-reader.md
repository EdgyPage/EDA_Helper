### Beginner reader — ticket 14

I reviewed the changed gallery wording and synthetic examples. I did not run a complete Workflow.

**Stops, most costly first**

1. `eda_helper/report_gallery.py:48` — “Rows by days” (from `graph.label`). **Stuck.** If I request separate Training and Validation histograms, both entries have the same title and Topic link text. I expected to be able to choose Validation without opening each graph.
2. `eda_helper/report_gallery.py:81` — “Graph request {key} received {artifact.id}”. **A reread.** I expected an explanation of what went wrong. I had to compare the two IDs to infer that the drawing belonged to a different request.
3. `eda_helper/report_gallery.py:45` — “Missing page for {graph.key} in {topic}”. **A moment.** I wondered whether I had lost a file or the Report had failed to place the graph.

**Overclaims** — I found none in the changed wording.
