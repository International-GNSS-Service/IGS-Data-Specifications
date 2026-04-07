# IGS Web Services: Core API Specification

**Domain:** API & Data Distribution

## 1. Overview

This specification defines the canonical routing, versioning, and discovery protocols for the International GNSS Service (IGS) Web Services. The objective is to provide a deterministic, extensible, RESTful contract that abstracts the underlying storage formats (e.g., Apache Iceberg, RINEX files) from their exchange.

To ensure interoperability across a federated network of independent data centers, this specification enforces a strict resource hierarchy, segregates metadata from measurement payloads, and mandates a standardized conformance mechanism for distributed discovery.

## 2. Universal Routing Protocol

All compliant IGS web services MUST structure request URIs according to a strict four-tier hierarchy. Dynamic path variables (e.g., `/{station_id}`) are explicitly forbidden in the URI path to prevent routing collisions and schema polymorphism. All spatial, temporal, provenance, etc. filtering MUST be executed via URL query parameters.

**Canonical Path Structure:** `/{domain}/{product}/{version}/{aspect}`

### 2.1 Node Definitions

| Node | Name        | Description                                                                                                                             | Examples                                                    |
| :--- | :---------- | :-------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------- |
| 1    | **Domain**  | The high-level scientific category representing the physical phenomena or geodetic component.                                           | `observations`, `orbits`, `biases`                          |
| 2    | **Product** | The specific physical realization, estimation strategy, or data source. This node dictates the exact returned data schema (Arrow/JSON). | `raw` observations, `high_rate` positions, `precise` orbits |
| 3    | **Version** | The major version of the specific Product contract. Minor versions are not permitted in the path.                                       | `v1`                                                        |
| 4    | **Aspect**  | The functional facet of the data being requested.                                                                                       | `data`, `metadata`, `availability`, `qa`                    |

### 2.2 The Product Registry

The explicit list of approved Domains and Products is maintained outside this document to allow for scientific expansion. For the canonical list of supported endpoints, refer to the [IGS Web Services Product Registry](./products.md) or query a data center's root [conformance endpoint](#51-the-root-conformance-endpoint) for supported products.

## 3. Standardized Aspects

To ensure a predictable developer experience and prevent schema bloat, functionalities are separated into distinct terminal nodes called **Aspects**. A product MUST NOT mix these functionalities within a single endpoint response.

### 3.1 `/availability`

Returns the spatio-temporal inventory for the requested product.

- **Scope:** Used for discovery and data presence verification
  - "When did ALGO00CAN begin supporting multi-constellation observations?"
  - "What stations are producing realtime GIPSYx high-rate positions"
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

### 3.2 `/data`

Returns the primary scientific measurement payload.

- **Scope:** Used to retrieve the scientific measurement(s).
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON and/or legacy formats via content negotiation. For example:
  - `GET /observations/raw/v1/data` MAY support RINEX output via `Accept: application/vnd.igs.rinex; version=4`.
  - `GET /orbits/precise/v1/data` MAY support SP3 output via `Accept: application/vnd.igs.sp3`.
  - See [§5.3 Partial Content Negotiation Implementation](#53-partial-content-negotiation-implementation-http-406)

### 3.3 `/metadata`

Returns the "Runtime Context" required to physically interpret or process the data payload.

- **Scope:** This is the modern equivalent of metadata in a file header. It is **not** a replacement for the long-term Sitelog/GeodesyML history. It provides a minimal, contextual snapshot of the hardware, constants, or strategies valid for the complementary `/data` aspect for the requested filters.
- **Format:** Defaults to JSON.

- **Examples:**
  - `/observations/raw/v1/metadata`: Returns the antenna type, receiver firmware, etc. Functionally equivalent to the RINEX header.
  - `/orbits/precise/v1/metadata`: Returns the Analysis Center (AC) identifier, the terrestrial reference frame (e.g., IGS20), the time system (e.g., GPST), and the applied satellite phase center offset (PCO) model (e.g., igs20.atx).
  - `/biases/satellite/v1/metadata`: Returns the Analysis Center (AC), the bias representation type (e.g., OSB or DCB), the reference signals used for the clock datum alignment (e.g., the C1W/C2W ionosphere-free combination), and the applied unit of measure (e.g., ns or cycles).
  - `/positions/ac/v1/metadata`: Returns the Analysis Center processing strategy, ocean tide loading model, and reference frame (e.g., `IGS20`).

### 3.4 `/qa`

Returns algorithmic quality control metrics and performance indicators (e.g., RMS values, algorithmic cycle slip detection, multipath combinations).

- **Scope:** Standardized quality metrics for a given product.
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

## 4. Versioning Strategy

IGS Web Services employ **Product Level Versioning**.

The version identifier (e.g., `v1`) MUST be placed immediately preceding the aspect (`/observations/raw/v1/data`).

### 4.1 Rationale & Constraints

This architecture explicitly rejects Domain-Level versioning (e.g., `/positions/v1/...`). Domain-level versioning creates "Compliance Limbo" in a federated network, forcing independent data types (e.g., slow-moving AC position schemas and rapidly evolving 1Hz PPP schemas) to update in lock-step.

By versioning at the Product level:

1.  **Independent Evolution:** products can iterate through major versions without forcing deprecation of stable legacy schemas.
2.  **Granular Contracts:** The URL path itself acts as the unit of technical commitment for the data center.

### 4.2 Version Stability and Evolution

To provide a reliable foundation for automated research and operational monitoring, each Product version (e.g., `v1`) carries a specific stability guarantee.

#### 4.2.1 Non-Breaking Changes (In-Place Updates)

New features that do not disrupt existing client parsing logic MAY be introduced within the lifetime of a single major version. These are considered additive and do not trigger a version increment.

- **Optional Fields:** Adding new, optional columns to an Apache Arrow schema or new keys to a JSON metadata object.
- **New Metadata:** Populating previously `null` fields in a `/metadata` response as higher-fidelity information becomes available.
- **Performance Optimizations:** Backend changes that improve response latency or throughput without altering the logical structure of the payload.

#### 4.2.2 Breaking Changes (Version Increments)

Any change that fundamentally alters the contract between the server and the client MUST trigger a major version increment (e.g., from `v1` to `v2`). Breaking changes include:

- **Field Removal:** Deleting a column from an established `/data` schema.
- **Type Mutation:** Changing a field's data type (e.g., converting a `float64` to a `timestamp(ns)`).
- **Structural Reorganization:** Changing units (e.g., meters to millimeters) or altering the coordinate reference system.
- **Aspect Requirement Changes:** Promoting an optional aspect to a required status.

### 4.3 The `vnext` Staging & Experimental Pattern

The IGS reserves the special version identifier **`vnext`** to serve as a sandbox for both entirely new products and proposed breaking changes to existing products.

#### 4.3.1 New Product Incubation

When a new product is introduced (e.g., `orbits/leo`), it MUST debut as `vnext`. This allows the community to iterate on the schema before it is "frozen" into a stable `v1` path.

#### 4.3.2 Schema Evolution (Staging Breaking Changes)

In accordance with **Section 4.2.2**, when a breaking change is proposed for an existing integer-versioned product, the proposed schema SHOULD be hosted at the `vnext` node for a designated trial period. This enables users to update client libraries before the official promotion to a new stable version (e.g., `v2`).

#### 4.3.3 Stability Guarantee

Unlike integer-versioned nodes (e.g., `v1`, `v2`), the `vnext` endpoint provides **no guarantee of backward compatibility**. The schema may change frequently based on community feedback. Once a `vnext` schema is deemed stable by the relevant IGS Working Group, it is promoted to the next available integer version, and the `vnext` node is cleared for the next cycle of innovation.

## 5. Federated Implementation & Conformance

The IGS community consists of heterogeneous data centers with varying capabilities, responsibilities, and funding. The API is designed to support staggered rollout and partial implementation.

### 5.1 The Root Conformance Endpoint

To prevent blind querying across the network, every compliant IGS Web Service node MUST implement a root-level discovery endpoint (`GET /`).

- **Format:** The response MUST be a JSON object conforming to OGC API capabilities standards.
- **Payload:** It MUST contain a `conformsTo` array listing the specific URI identifiers for the Product contracts the server currently implements.

**Example Payload:**

```json
{
  "title": "Foo Data Center IGS Web Services",
  "conformsTo": [
    "https://igs.org/spec/api/observations/raw/v1",
    "https://igs.org/spec/api/positions/ac/v1",
    "https://igs.org/spec/api/positions/high_rate/vnext"
  ]
}
```

- **Client Logic:** Client applications SHOULD poll this endpoint to map the capabilities of a specific data center before initiating bulk data requests.

- **Request limits (optional):** The payload MAY include a `limits` object advertising per-contract constraints so clients can plan fan-out (see [§7.1](#71-advertising-limits)).

### 5.2 Partial Aspect Implementation (HTTP 501)

A data center MAY implement a Product (e.g., `/observations/raw/v1`) without supporting all predefined aspects.

If a client requests an aspect that is not supported by the hosting center (e.g., `/qa`), the server MUST return an `HTTP 501 Not Implemented` status code.

- **Behavioral Note:** A `501` signals that the URI path is structurally valid under the IGS specification, but the requested functionality is absent at this node. Servers MUST NOT return an `HTTP 404 Not Found` in this scenario, as `404` implies the Product itself does not exist.

### 5.3 Partial Content Negotiation Implementation (HTTP 406)

A data center MAY implement a Product without supporting all possible output formats (or output format versions).

If a client requests a format (e.g., RINEX, SP3) via the `Accept` header that the server does not support, the server MUST return an `HTTP 406 Not Acceptable` status code.

Section 5 defines **when** federated deployments use particular status codes (`404`, `406`, `501`). **How** error information is carried in response bodies (when a body is sent) is specified in [§6](#6-error-responses-rfc-9457).

## 6. Error responses (RFC 9457)

When a server returns a **response body** for a **4xx** or **5xx** error, it SHOULD use **Problem Details for HTTP APIs** ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)).

### 6.1 Problem Details envelope

- **Content-Type:** `application/problem+json` (unless content negotiation yields another registered Problem Details media type).
- **Members** (RFC 9457): `type` (URI), `title` (string), `status` (integer, same as HTTP status). `detail` and `instance` SHOULD be set when they improve client or operator diagnostics.

The `type` URI SHOULD identify a stable problem category (e.g. under a future `https://igs.org/problems/` namespace). Clients MAY treat unknown `type` values as generic errors.

### 6.2 Validation failures (`422`)

For **`422 Unprocessable Content`** (e.g. invalid or conflicting query parameters), the Problem Details object SHOULD include an extension member **`errors`**: an array of objects, each with:

| Member     | Required | Description                                                                                           |
| :--------- | :------- | :---------------------------------------------------------------------------------------------------- |
| `message`  | Yes      | Human-readable explanation.                                                                           |
| `location` | Yes      | Where the error applies (e.g. `query.station_id`, or a JSON Pointer if a request body is used later). |
| `value`    | No       | Submitted value, if safe and useful to echo; omit for secrets or huge input.                          |

The `location` field is an IGS extension; RFC 9457 permits additional members.

**Example (illustrative):**

```json
{
  "type": "https://igs.org/problems/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "One or more parameters failed validation.",
  "errors": [
    {
      "message": "upper bound must be exclusively greater than lower bound",
      "location": "query.upper_bound",
      "value": 42
    }
  ]
}
```

## 7. Request limits and client request fan-out

Large temporal windows or many stations can exceed what a single response can carry. The API does **not** rely on server-driven cursor pagination for the primary `/data` payload; clients **decompose** requests using advertised limits and **merge** results (e.g. Apache Arrow tables) locally.

### 7.1 Advertising limits

Servers SHOULD advertise applicable limits in the root **`GET /`** response alongside `conformsTo`, so clients can compute fan-out without probing.

- **Shape:** An optional top-level member **`limits`**: an object whose keys are **the same URIs** as entries in `conformsTo` (product or aspect contract URIs, per how the data center advertises them), and whose values are objects with **product-defined** limit fields (e.g. `max_epochs`, `max_stations`).

**Example (illustrative):**

```json
{
  "title": "Example Data Center IGS Web Services",
  "conformsTo": ["https://igs.org/spec/api/observations/raw/v1"],
  "limits": {
    "https://igs.org/spec/api/observations/raw/v1": {
      "max_epochs": 115200,
      "max_stations": 1
    }
  }
}
```

Only contracts listed in `conformsTo` need corresponding `limits` entries; omitted keys mean limits are unspecified or left to implementation documentation.

### 7.2 Request too large (`413`)

If a request exceeds an **advertised** limit or an implementation’s **hard** cap, the server SHOULD return **`413 Payload Too Large`**.

The response body SHOULD be Problem Details ([§6](#6-error-responses-rfc-9457)) and SHOULD include enough `detail` (and optional extension members) for the client to adjust the request (e.g. which limit was exceeded and its maximum).

### 7.3 Client responsibilities

Clients that request **large** time ranges or **many** stations SHOULD:

1. Read **`limits`** from `GET /` for the relevant `conformsTo` URI.
2. Split work into **parallel** `GET` requests to `/{domain}/{product}/{version}/data` (and other aspects if needed) that respect those limits.
3. **Merge** responses deterministically (e.g. concatenate Arrow streams, sort or deduplicate per product rules).

This pattern is **client-side fan-out**; servers are not required to implement internal pagination or “next page” links for the primary payload.
