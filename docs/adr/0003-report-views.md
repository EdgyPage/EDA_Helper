# Show each Report page in three views over one set of sentences

Every Report page can be read in three Report views, named by how deep the reader goes:
Brief, Decide and Evidence. A view chooses what is shown, what is folded and in what order;
it never rewords a sentence and never removes a Principal finding, a warning beside one, or
a Citation chip. A page opens in Evidence, since the analyst who ran it reads it first, and a
link names the view it opens in, so a page sent on opens where the sender chose.

People who act on a Report read it differently from the analyst who ran it. Testing three
reader personas on today's Reports, the operations manager read up to about 48,000 words to
answer five questions; with the views it opened one to three pages. One page with a toggle
keeps a single set of sentences to hold honest, where a page per reader, or a view that
rewrites the page, would triple the wording to check and let the readers' copies drift apart.

## What each view is

- **Brief** leads with the Principal findings in plain words, each with its number, its
  interval and where its detail is.
- **Decide** groups the findings by how sure they are: consistent on the rows set aside,
  different there, measured there, or not checked and why. The words are in each group's
  heading.
- **Evidence** shows everything a page holds, each Topic as its question, its answer and
  the trail of evidence beneath.

These designs were picked from three variants of each view, each read by every persona on
harder tasks, so each view's cost to the other readers was measured, not only its gain to
its own reader.

## Every finding says where its detail is

A summary can't answer every follow-up question a reader has. The personas who read Brief
and Decide answered a follow-up whose answer only the Data packet held far less often than
the analyst did, in every design tried; the gap between readers was bigger than the gap
between designs. So every Principal finding and Headline names where its detail is, down to
the packet file, and the overview says once that the packet holds every table. A reader who
wants more numbers is shown where to go, and the summary stays short.

## Sentences come from templates behind one seam

Headlines, Principal findings and their pointers are written from fixed templates in each
Workflow's Report code, and each claims no more than its interval allows. They sit behind one
seam, so a later library that compiles claims into statistically justified English can
replace the templates without changing the views.

## What leads is one seam

Which results lead a Report is a judgement the Toolbox makes for its reader, so it sits at one
seam that a later change edits in three places, and nowhere else: how many Principal findings
lead (`report_claims.FEWEST_FINDINGS` and `MOST_FINDINGS`: 3 to 5, or 1 or 2 with a line saying
why, or the line saying there are none); which findings lead (each Workflow's
`_principal_findings`); and whether a section opens with a Headline (its `Section`'s
`headline`; none gives a plain label).

## Considered and rejected

- **Only the shared fixes, with no views.** Findings first, Headlines, one graph a section
  and folded methods helped every reader, but alone they leave the analyst's page as the only
  page; the views are what made the short reads possible.
- **Two views.** Decide served the director's choices in a way neither Brief nor Evidence
  did, at the smallest cost to the other readers.
- **One ranker that picks every Workflow's findings.** Only a Workflow knows which of its
  results answer its question; a ranker over all of them is the claims library's work.
