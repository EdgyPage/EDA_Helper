# 06: beginner reader on elastic net's left-out intervals

Read on the first wording: "elastic_net-all's intervals for order_value were left out, since
they can't be fitted on the Validation part." followed by the refit's own refusal.

Stops:
- "intervals ... can't be fitted": intervals aren't fitted, the least-squares refit is. It took
  a second read to see that only the table was gone.
- The passed-on refusal ("a combination of the terms before it (or never varies)... so the
  model can't tell their effects apart") read as if elastic net itself had failed. It also
  doesn't say which of its two cases happened.
- Its advice, "Leave one of them out of the Predictors", is wrong for this case. The term is
  fine on the Training part, and dropping the Predictor costs the model to save a table.

Suggested: say the intervals table was left out because a kept term can't be refitted on the
smaller Validation part; say the model, its scores and its Leaderboard place are unaffected;
end on "nothing needs to change".

Taken: the warning was rewritten that way, and the refit's refusal and its advice are no longer
passed on.
