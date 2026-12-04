# Discovery

_Know before you download_

What data exists, and how good it is, is published as a product in its own right, derived the same way at every data center.

```{figure} figures/discovery.svg
:name: fig-discovery
:class: col-page-right
:alt: Three panels. A network of stations by day, colored by coverage, with one partial station-day highlighted; that day by constellation and hour, with one Galileo hour partly missing; and one satellite signal, G05 1C, over the day, showing its signal-to-noise ratio while tracked, a gap, and two loss-of-lock events.
:width: 100%

From the whole network to one satellite signal. Each panel answers a different question from the same availability tables.
```

## 1. Today

To learn whether a station tracked a particular signal, or how complete a day is, a user downloads the data and runs quality checks locally. Inventories are file listings: they show that a file exists, not what is in it.

Where data centers publish quality summaries, each computes them its own way, so the summaries cannot be compared between centers, and a network-wide view means collecting and reconciling them by hand.

## 2. The Shift

**Every product publishes its availability.** Alongside its data, each product has an availability aspect: small tables that summarize what the data contains and how good it is, at several levels of detail.

**Availability is deterministic.** It is computed from the stored data by rules the specification defines. Two data centers holding the same data compute the same availability, so their summaries can be compared directly.

**Every level of detail reads the same source.** Coarser summaries are exact roll-ups of finer ones. A coverage map of the whole network and a check of one signal on one satellite read the same tables, and agree.

**Availability makes verification possible.** Each summary carries a count of the rows it covers and a fingerprint of their content, which data centers compare to confirm they hold the same data (see [Federation](federation.md)).

## 3. Observations

For observations, availability is kept at five levels of detail, by station, constellation, satellite, signal, and satellite signal, in 5-minute, hourly, and daily bins. It records:

- **Presence:** epochs, observations, and the constellations, satellites, and signals tracked in each bin.
- **Tracking quality:** loss-of-lock counts, signal-to-noise statistics, and satellites per epoch.
- **Integrity:** a count and a fingerprint of the observations in each bin.

## 4. Finding What Exists

Availability makes the whole network searchable by what the data actually contains. A user can find every station that tracked Galileo E5a last year, or every day a station recorded data, without downloading any observations.

## 5. Specified In

- [Product Schemas: Observation Availability](../schemas/observations/v1/availability-spec.md)
- [Integrity Hash](../schemas/observations/v1/integrity-hash.md)
