# R-07 Probability calibration on repeated HeartSteps decisions

The first HeartSteps V1 comparison used the time split from #9579. The same
prompt grid produced different apparent leaders under two answer encodings.
Check whether a monotone calibration on prior records from other people
reduces Brier loss without introducing future knowledge.

1. Use the already ordered opportunities per person. First floor(n/2) form
   history. Score the remaining opportunities. Withhold all decisions of
   each test subject from that fold's fitting step. Exclude the first
   decision of each training subject. For each subsequent history feature
   use only strictly earlier outcomes from that person. Freeze the test
   history at the midpoint.
2. Build independent inputs from the two possible assignment scores for
   the same pre-decision state. The fitter sees the observed arm of prior
   records and the binary indicator that a step was recorded. It never
   sees any future outcome or future assignment. Fit isotonic regression
   pooled across arms on the other people's history, interpolating inside
   the observed range and clipping beyond the endpoints. Apply the same
   function to both potential scores.
3. Reject duplicate decisions, invalid probability grids, malformed binary
   fields, empty calibration folds or histories. Altering future assignments
   and outcomes must leave both recalibrated scores intact. Altering one
   person's training outcomes without changing their final history band
   must leave that person's results unchanged.
4. Reuse paired participant-level scoring and the existing half-budget IPW
   diagnostic externally. Verify on the 37-person public HeartSteps dataset
   against a second implementation. This is an exploratory comparison on
   reused data. Neither live delivery nor approval of an R-16 update follows.

The module accepts only precomputed scores and minimized decision records.
No raw downloads, inference, individual exports or production changes.
