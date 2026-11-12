# STA integration

Fork: https://github.com/smiley-hub/STA

Upstream: https://github.com/SukruEraslan/sta

Verified revision in both repositories: `8c3939e4acbcc524babdaadb08a0f20378470d47`.

The downloaded reference checkout was removed after integration. The application
uses `sta_core.py`; it does not need the original `STA.py`, the tolerance version,
or `sta-ds`. Those files can be retrieved from the fork at the revision above
if needed later.

`sta_core.py` ports the functions from `getNumberedSequence` through
`getValueableAoIs` in `STA.py`. The original algorithm is credited to Sukru
Eraslan and collaborators; consult the upstream README for publications.
This uses the basic STA algorithm, not `STA_withToleranceLevel.py`.

Port changes: dictionary keys are lists for indexed Python 3 access; area names
are passed to `getNumberedSequence` instead of loading a global segmentation
file; no-common-instance termination becomes a catchable ValueError. The
two-pass threshold, duration ranking, sample counting, position scoring and
final ordering are preserved. The adapter collapses adjacent identical output
labels using full names (the original final helper assumed single characters).

`handwriting_sta.py` replaces the eye-tracking preparation with a shared grid
in tablet coordinates. Each recorded point is treated as one event. Its duration
is the time to the next sample, in milliseconds, assigned to its current cell.
The last sample has duration zero because its end time is unknown. No samples
are dropped, and nondecreasing timestamps are required. Counts therefore mean
tablet samples, not eye fixations. Sampling-rate differences can affect STA.

The default 4-by-4 grid uses joint coordinate bounds across the selected
recordings. It is exploratory, not a validated handwriting segmentation.
Explicit shared bounds can be passed for reproducibility across runs. No
per-recording alignment or normalization is performed. Compare recordings of
the same task with compatible coordinate systems; inputs are not automatically
filtered by subject, HW/SIG task or condition. Hover samples remain included.

The SVG connects area centres in STA order. It is an area-level summary, not
reconstructed handwriting or a future-position prediction. A single recording
is labeled a demonstration, not evidence of a shared trend. No common instance
is reported explicitly without inventing a path. Equal-score ordering follows
upstream's stable sorting and reversal, so input order can affect ties.
