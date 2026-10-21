# IGS Data and Service Specifications

This site documents the schemas, web service APIs, and protocols that define how GNSS data is structured, exchanged, and synchronized across IGS-compatible services.

The specifications here are intended for:

- **Data service implementors** building IGS-compatible APIs
- **Client developers** consuming GNSS data programmatically
- **Data engineers** designing pipelines that ingest, validate, or replicate GNSS observations
- **Researchers** who need a precise, stable reference for the data model

---

## What's in This Site

### [Conventions](conventions/README.md)

Cross-cutting conventions shared by the schemas and web services, such as canonical constellation and satellite identifiers.

### [Product Schemas](schemas/README.md)

Canonical definitions for how GNSS data is represented at rest and in transit. Schemas define field names, types, constraints, and versioning rules, and serve as the shared contract between services, pipelines, and clients.

### [Web Services](web_services/README.md)

HTTP API conventions and endpoint specifications for IGS-compatible data services. Covers routing structure, versioning strategy, federated conformance, and per-product API contracts.

### [Synchronization Protocol](sync-protocol.md)

A hash-based drill-down protocol for comparing and reconciling GNSS observation data across federated nodes without full data transfer.

### [Software](software/README.md)

A curated index of open-source libraries and tools for working with GNSS data.

### [Decisions](decisions/ADR-001.md)

Architecture Decision Records (ADRs) documenting the rationale behind key design choices.

---

## Versioning

Schemas and APIs are versioned explicitly. Breaking changes require a new version. Non-breaking additions (new optional fields, new product specifications) are made in-place within the current version.

## Contributing

Contributions are welcome via pull request on [GitHub](https://github.com/International-GNSS-Service/IGS-Data-Specifications). New schema definitions, API specifications, and ADRs should follow the conventions established in existing documents.

For local build setup and the documentation workflow, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

This project is licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
