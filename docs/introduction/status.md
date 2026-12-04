# Status

The direction is set; many details are not. This page summarizes where the work stands, measured against the outcomes the project charter expects, and what is still to be decided.

## 1. Progress by Expected Outcome

**A reference architecture for IGS data systems.** This introduction describes it. The web service conventions (routing, conformance, versioning, errors) and the synchronization protocol are specified; the metadata model and streaming are being drafted.

**Recommendations for modernizing key data formats.** The observations schema is specified, with its availability and integrity hash. The navigation schema is being drafted. Schemas for the other IGS products are not yet started.

**Prototypes and validation of interoperable workflows.** A prototype is in development.

**Guidelines for data quality, validation, and metadata standards.** Observation availability and the integrity hash define deterministic quality summaries and verification between data centers. The metadata model is being drafted.

**A roadmap for long-term adoption.** [Adoption](adoption.md) describes the approach: one product at a time, with legacy formats kept throughout.

| Product | Schema | Availability |
| --- | --- | --- |
| Observations | Specified | Specified |
| Broadcast navigation | Drafting | |
| Station metadata | Drafting (metadata model) | |
| Orbits, clocks, biases | Not started | |
| Coordinates, antenna calibrations | Not started | |
| Ionosphere, troposphere | Not started | |
| Real-time positions | Not started | |

## 2. Open Decisions

- How permanent identifiers are assigned and shared between data centers.
- How the catalog is hosted and replicated: one for the IGS, one per data center, or both.
- How metadata is replicated between data centers.
- How new product schemas are proposed, reviewed, and adopted within the IGS.
- Which products are specified after observations and navigation.
- Whether site logs, or a successor, describe a whole site, so that equipment shared between stations is recorded once.

## 3. How to Get Involved

Participation in the pilot project is open to all IGS Associate Members. Analysis centers, data centers, infrastructure and station providers, data architects, user communities, observers, and experts from other domains are all needed.

- **Join the project:** sign up to the project's mailing list, [igs-dapp](https://lists.igs.org/mailman/listinfo/igs-dapp). Members receive updates on meetings, working documents, and the formation of task forces.
- **Task forces:** technical work is driven by ad hoc task forces, each dedicated to a specific challenge and deliverable.
- **Review and contribute:** discuss and propose changes to these specifications through issues and pull requests on [GitHub](https://github.com/International-GNSS-Service/IGS-Data-Specifications). See [Contributing](../CONTRIBUTING.md).
