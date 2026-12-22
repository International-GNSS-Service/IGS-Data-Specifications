# API Specification

This specification defines the canonical HTTP API for the International GNSS Service (IGS) Web Services. The objective is a deterministic, extensible contract that abstracts underlying storage formats (e.g., Apache Iceberg, RINEX files) from their exchange.

Independent data centers implement these conventions to enable **federated interoperability** — exposing GNSS data in a predictable, composable way without forcing uniform infrastructure or rollout schedules.

Cross-cutting concerns — routing, authentication, conformance, errors, request limits, and versioning — are documented in the pages nested under this section. Product-specific endpoint contracts follow the same conventions.

---

## Product Endpoint Specifications

Each data product has its own specification covering request parameters, response schema, and available aspect endpoints.

### Observations

- **[Observations endpoint](observations/observations.md)** — `GET /observations/v1` — retrieve GNSS observation records for a station and time window
- **[Availability endpoints](observations/availability.md)** — `GET /observations/v1/station-availability` and its finer-grained variants — query data coverage and aggregated integrity hashes without fetching observations

---

## Implementation Notes

Services are not required to implement every product, aspect, or representation. Each service declares what it supports through the [conformance endpoint](conformance.md#the-conformance-endpoint). See [Conformance](conformance.md) for how servers respond to requests for products, aspects, or representations they don't support.

Services MAY also offer products, aspects, and query parameters that this specification does not define, using the reserved `ext-{vendor}-` and `ext_{vendor}_` prefixes. See [Vendor-Defined Products and Aspects](routing.md#vendor-defined-products-and-aspects).
