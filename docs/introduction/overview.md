# Overview

## 1. The Vision

The IGS Pilot Project on Data Architecture is working toward one destination:

> Every IGS product, from observations to orbits, clocks, biases, coordinates, ionosphere, and troposphere, is defined by a canonical schema built on open standards, discoverable before download, and served the same way by every data center.

```{figure} figures/system.svg
:name: fig-system
:class: col-page-right
:alt: Stations and analysis centers feed federated data centers. Each center holds products defined by canonical schemas, with availability tables. Centers verify each other by count and hash. Users receive the same rows as web services, tables, or legacy files. Analysis centers consume products and contribute new ones.
:width: 100%

Data flows from stations and analysis centers into federated data centers, which serve it to users in whatever form they need. Analysis centers are both users and sources: they consume observations and contribute orbits, clocks, and other products back into the system.
```

## 2. Products

The vision covers every IGS product, not only observations. Each product exchanged today in its own file format becomes a canonical schema in the same system. The table is illustrative, not a commitment or an order of work.

| Today | Product |
| --- | --- |
| RINEX observation | Observations |
| RINEX navigation | Broadcast navigation |
| SP3 | Precise orbits |
| RINEX clock | Satellite and station clocks |
| Bias-SINEX | Code and phase biases |
| ANTEX | Antenna calibrations |
| SINEX | Station coordinates and solutions |
| IONEX, ROTI maps | Ionosphere |
| SINEX_TRO | Troposphere |
| Site logs | Station metadata |

New products follow the same pattern from the start: high-rate positions, zenith wet delay, precipitable water vapor, and others not yet defined.

Observations come first. Every other product depends on them, and they exercise every part of the architecture: schemas, discovery, and federation. They are the worked example, not the scope.

## 3. Principles

Four principles shape the architecture.

**[Canonical Schemas](canonical-schemas.md).** Every product is defined by a strict, typed schema, independent of how it is encoded. RINEX, SP3, and the other formats remain available as encodings of the same content, and data can be queried directly instead of parsed from files.

**[Discovery](discovery.md).** What data exists, and how good it is, is published as a product in its own right, computed the same way at every data center. Users decide what to fetch before downloading anything.

**[Federation](federation.md).** Data centers implement a shared contract to the extent each chooses, and advertise what they serve. They verify that they hold the same data by comparing counts and hashes, not by copying files.

**[Open Standards](open-standards.md).** The architecture builds on widely used open standards for data and web services, so users and data centers work with general-purpose tools. IGS specifies only what those standards leave open.
