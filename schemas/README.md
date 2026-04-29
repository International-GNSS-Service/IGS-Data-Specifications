# Data and Product Schemas

This repository defines the **exchange schemas** used by the API for representing GNSS data and derived products.  
These specifications ensure that all services and clients interacting with the API use **consistent, well-defined data structures**.

The schemas describe the structure, fields, and constraints for the main GNSS data types exposed by the system. They are intended to support:

- **Interoperability** between services and clients
- **Stable data exchange formats**
- **Validation of API responses**
- **Future extensibility of the GNSS data platform**

The specifications in this section should be treated as the **canonical definitions** for how data is represented when transmitted through the API.

---

## Available Specifications

This repository currently includes the following schema specifications:

### Raw Observations (v1)

- [Observation Specification](./raw_observations/v1/observation-spec.md)  
  Defines the schema for **GNSS observation data**, including timestamps, satellite identifiers, and measurement types.

- [Availability Specification](./raw_observations/v1/availability-spec.md)  
  Describes the structure used to represent **data availability for stations across time ranges**, allowing clients to determine whether observation data exists for a given station and period.

- [Availability Hash](./raw_observations/v1/availability-hash.md)  
  Defines the **hashing strategy used to represent availability states**, enabling efficient caching, synchronization, and change detection of availability information.

---

## Purpose

These schemas provide a shared contract between:

- API servers
- Data processing pipelines
- Client applications
- External data consumers

By relying on these definitions, different components of the GNSS data infrastructure can exchange information reliably without needing to reinterpret or re-map field meanings.

---

## Versioning

Schema definitions may evolve over time as the API and data products expand.  
When changes occur:

- Backward-compatible additions will be preferred.
- Breaking changes will require a **new schema version**.

Clients are encouraged to rely on **explicit schema versions** where provided.

---

## Design Principles

The schema specifications follow several guiding principles:

- **Clarity** – fields are explicitly defined and documented
- **Consistency** – naming and structure remain uniform across products
- **Extensibility** – schemas allow future GNSS signals, constellations, or products
- **Efficiency** – representations support scalable querying and transmission

---

## Relationship to the API

These schemas define the **data model used by the API endpoints**, including:

- `/raw_observations/v1`
- `/raw_observations/v1/availability`
- `/station-metadata/v1`

API responses should conform to the relevant schema definitions described in this directory.

---

## Extending the Schemas

When introducing new GNSS products or derived datasets, new schema specifications should:

1. Be documented in a dedicated Markdown file.
2. Clearly describe required and optional fields.
3. Include examples of valid payloads.
4. Reference any related specifications.

This ensures that the ecosystem remains **predictable, interoperable, and easy to maintain**.
