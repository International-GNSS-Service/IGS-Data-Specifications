# Product Schemas

This repository defines the **exchange schemas** used by the API for representing GNSS data and derived products.  
These specifications ensure that all services and clients interacting with the API use **consistent, well-defined data structures**.

The schemas describe the structure, fields, and constraints for the main GNSS data types exposed by the system. They are intended to support:

- **Interoperability** between services and clients
- **Stable data exchange formats**
- **Validation of API responses**
- **Future extensibility of the GNSS data platform**

The specifications in this section should be treated as the **canonical definitions** for how data is represented when transmitted through the API.

---

## Product Specifications

This repository includes the following schema specifications:

### Observations

- [Observation Specification](./observations/v1/observation-spec.md)

  Defines the schema for **GNSS observation data**, including timestamps, satellite identifiers, and measurement types.

  `GET /observations/v1` - [API endpoint](../web_services/observations/observations.md)

- [Observation Availability Specification](./observations/v1/availability-spec.md)

  Describes the tables used to represent **what observation data exists** for each station and time bin, by constellation, satellite, signal, and satellite signal, and how fit it is for a given purpose, allowing clients to discover data and data centers to synchronize it without transferring observations.

  `GET /observations/v1/station-availability` (and `constellation-`, `satellite-`, `signal-`, `satellite-signal-availability`) - [API endpoints](../web_services/observations/availability.md)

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

## Extending the Schemas

When introducing new GNSS products or derived datasets, new schema specifications should:

1. Be documented in a dedicated Markdown file.
2. Clearly describe required and optional fields.
3. Include examples of valid payloads.
4. Reference any related specifications.

This ensures that the ecosystem remains **predictable, interoperable, and easy to maintain**.

---

## Schema Extensibility

A data center MAY add **vendor-defined fields** to a canonical schema, such as local metadata or research measurements, without waiting for them to be standardized. These rules apply to every product schema, in every representation (e.g., Apache Arrow, Parquet, Iceberg, JSON). `{vendor}` is the data center's registered vendor token (see [Vendor Identifiers](../conventions/vendor-identifiers.md)).

### Naming

A data center carries its vendor-defined fields in a **vendor struct**: a struct named `ext_{vendor}`. Each field of the struct has a snake_case name with no prefix, and is addressed as `ext_{vendor}.{name}`.

- **Placement:** The vendor struct is a top-level field of the schema. A schema with nested canonical structs MAY also carry a vendor struct inside a canonical struct, to extend that struct.
- **One struct per level:** A vendor has at most one vendor struct at each level, holding all of its fields for that level. Vendor-defined fields MUST NOT appear outside a vendor struct (e.g., as `ext_{vendor}_{name}` columns).
- **Contents:** Fields inside a vendor struct, including nested structs, need no prefix, because the struct is already in the vendor's namespace.

A vendor-defined product (see [Vendor-Defined Products and Aspects](../web_services/routing.md#vendor-defined-products-and-aspects)) defines its own schema, and its fields need no prefix.

### Rules

- **Nullable:** A vendor struct and every field in it MUST be nullable. A row is valid with every vendor struct null or absent.
- **No change to canonical meaning:** Vendor-defined fields MUST NOT change the meaning, units, or values of canonical fields, and MUST NOT add rows that the canonical schema does not define. A consumer that drops every vendor-defined field MUST be able to interpret the remaining data correctly.
- **Outside the row key and integrity hash:** Vendor-defined fields are never part of a row's key or of any integrity hash. Two rows that differ only in vendor-defined fields are the same row.
- **Not synchronized:** The [Synchronization Protocol](../sync-protocol.md) covers canonical fields only. A data center is not required to store or replicate another data center's vendor-defined fields, and MAY drop them on ingestion.
- **Ignored by consumers:** Consumers MUST ignore vendor-defined fields they do not recognize.
- **Opt-in delivery:** In web service responses, servers SHOULD omit vendor-defined fields unless the client requests them, e.g., by naming `ext_{vendor}` or `ext_{vendor}.{name}` in a product's `properties` query parameter (see [Vendor-Defined Query Parameters](../web_services/routing.md#vendor-defined-query-parameters)). Representations that cannot carry them (e.g., RINEX) omit them.

### Field IDs

Formats that identify fields by number (e.g., Apache Iceberg and Parquet field IDs) assign those numbers per table. Field IDs are not part of the exchange contract: schemas identify fields by name, and the field IDs of one data center's tables need not match another's. Vendor extensions MUST NOT rely on field IDs being consistent across data centers.

### Standardization

A vendor-defined field follows the same lifecycle as a vendor-defined product (see [Standardizing Vendor-Defined Products](../web_services/versioning.md#standardizing-vendor-defined-products)). When a field is standardized, it receives a canonical name outside the vendor struct in a new revision of the schema. Adding it is a non-breaking change when the field is nullable. A data center MAY populate both the vendor-defined and canonical fields during a transition period.
