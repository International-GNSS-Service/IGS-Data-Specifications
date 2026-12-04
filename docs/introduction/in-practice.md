# In Practice

People who work with GNSS data ask the questions below every day. Today, each takes manual work, local tooling, or cannot be answered at all. None of the answers need new measurements: they need the data already collected, structured so they can be queried.


% TODO: one prototype screenshot per question.

## Which stations tracked Galileo E5a last year?

**Today:** Download a year of observation files from every candidate station, and parse them to see which signals they contain.

**With the new model:** Query the signal availability tables for the year, and get the list without downloading any observations.

_[Discovery](discovery.md)_

## Is this data complete and clean enough for my use?

**Today:** Download it and run quality checks locally.

**With the new model:** Check coverage, tracked signals, loss of lock, and signal strength from the availability tables, at whatever level of detail you need, before downloading anything.

_[Discovery](discovery.md)_

## Do two data centers hold exactly the same observations?

**Today:** Compare file listings, sizes, or checksums, one file at a time. A difference inside a file, or a file that was re-created differently, goes unnoticed.

**With the new model:** Compare counts and fingerprints from each center's availability, narrowing from a year to a single signal of a single satellite in a single hour, without transferring any observations.

_[Federation](federation.md)_
