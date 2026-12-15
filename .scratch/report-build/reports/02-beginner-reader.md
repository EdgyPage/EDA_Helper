## Beginner reader report — Ticket 02

I reviewed the new Topic questions in Workflow order. I did not see a rendered Report or its numbers.

### Stops

- `eda_helper/report_topics.py:42` — “Which candidates were compared and why was one chosen?” **A moment.** I’d just read about pruning Predictors, so I thought these were candidate Predictors until the next question mentioned the chosen model.
- `eda_helper/report_topics.py:48` — “Which groups are poorly served and what might be missing?” **Stuck.** I couldn’t tell whether people received poor service or models made larger errors. I looked up *Lead* to understand that every model did worse for the group and that something unmeasured might help explain why.
- `eda_helper/report_topics.py:60` — “Which observations are represented and how was the Split constructed?” **A reread.** I expected a training and test split. I looked up *Split* to learn that Validation and Confirmation use separate data.
- `eda_helper/report_topics.py:63` — “How did those decisions change the population and its distributions?” **A reread.** I thought “those decisions” meant the Split just mentioned. I couldn’t tell whether to include earlier cleaning and exclusion decisions.
- `eda_helper/workflows.py:341–342` — “If the graph is right, how much might changing a Node affect the Target?” **A reread.** I pictured editing the graph. Looking up *Node* clarified that the change concerns a business quantity.
- `eda_helper/report_topics.py:93` — “How do outcomes differ across Periods?” **A reread.** I expected calendar intervals. I looked up *Period* to learn that changes in Predictor distributions distinguish neighboring spans.

### Possible overclaim

`eda_helper/report_topics.py:90` — “When did the underlying pattern change?” I read this as saying a change occurred, even though the glossary says the data may have no distinct Periods. “Did the pattern change, and if so, when?” leaves both outcomes open.

### Three costliest stops

1. “Poorly served” left me unsure what outcome was being measured.
2. “Those decisions” left the scope of the comparison unclear.
3. “Changing a Node” sounded like editing the graph.
