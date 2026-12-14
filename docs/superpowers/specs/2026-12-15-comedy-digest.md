# Verify the December 15 comedy research artifact finding

Job 152037964069 failed on one entry from #9924 even though the iOS change
itself scanned cleanly. Inspect the exact commit, document scope and confirm
that only the immutable artifact digest is adjudicated. Require the pinned
historical diff to fail before and pass after. Both a directory scan and
another commit containing the same bytes must still raise a finding. Keep
the detector, configuration, checkout and full-history job unchanged.
Do not print matches or include report content from the research packet.

The subsequent order-swapped summary in the same research branch produced
a second finding in job 152058346475. Independently repeat both controls for
that file. The tests must detect the same content elsewhere for both files.

Job 152103139951 finds a third artifact in the cross-model study on
the same branch. Require the pinned summary digest, the nine file
entries, the source check and both positive controls again. Preserve
detection for all other revisions, including future research summaries.
