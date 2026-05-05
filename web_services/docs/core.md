# IGS Web Services: Core API Specification

**Domain:** API & Data Distribution

## 1. Overview

This specification defines the canonical routing, versioning, and discovery protocols for the International GNSS Service (IGS) Web Services. The objective is to provide a deterministic, extensible, RESTful contract that abstracts the underlying storage formats (e.g., Apache Iceberg, RINEX files) from their exchange.

To ensure interoperability across a federated network of independent data centers, this specification enforces a strict resource hierarchy, separates supplementary aspects from the primary product payload, and mandates a standardized conformance mechanism for distributed discovery.

## 2. Universal Routing Protocol

All compliant IGS web services MUST structure request URIs according to the rules below. Dynamic path variables (e.g., `/{station_id}`) are explicitly forbidden in the URI path to prevent routing collisions and schema polymorphism. All spatial, temporal, provenance, and subsetting filters MUST be expressed via URL query parameters.

### 2.1 Service Root

All paths in this specification are **relative to a service root URL**. A compliant implementation MAY be deployed at a bare (sub)domain or mounted under an arbitrary sub-path prefix. Both of the following are valid deployments:

- `https://igsws.example.com` — service root is the bare domain; `raw-observations/v1` is reached at `https://igsws.example.com/raw-observations/v1`.
- `https://example.com/igs-ws` — service root is a sub-path; `raw-observations/v1` is reached at `https://example.com/igs-ws/raw-observations/v1`.

Wherever this specification writes a path such as `/{product}/{version}` or `GET /`, that path is resolved **relative to the service root**. Clients MUST resolve these paths against the service root URL rather than assuming they are absolute paths on the host.

Deployments SHOULD publish their service root URL through out-of-band channels (e.g., registry entries, documentation). The root conformance endpoint (`GET /`, see [§5.1](#51-the-root-conformance-endpoint)) is the in-band means for clients to verify and discover a service's capabilities once the root URL is known.

### 2.2 Canonical Path Structure

| URI pattern                         | Role                                                                                                                                                                                        |
| :---------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `GET /{product}/{version}`          | **Primary payload** for that product and major version. This is the normative interchange for the product (e.g., Apache Arrow, JSON, GeodesyML, or legacy formats negotiated via `Accept`). |
| `GET /{product}/{version}/{aspect}` | **Supplementary aspect** (optional per product): metadata, availability, QA, or other registered aspects. Aspects are defined per product in the [Product Registry](./products.md).         |

**Examples:**

- `GET /raw-observations/v1` — observation stream (default Arrow; RINEX, etc. per content negotiation).
- `GET /raw-observations/v1/metadata` — runtime context for interpreting that payload (e.g., RINEX-header-equivalent fields).
- `GET /raw-observations/v1/availability` — returns the spatio-temporal constellation/satellite/signal coverage of the raw observations.
- `GET /raw-observations/v1/qa` — provides quality assessment metrics or reports for the delivered product (e.g., MP1/2, SNR statistics).
- `GET /station-metadata/v1` — station sitelog / GeodesyML (or negotiated representation).

### 2.3 Product identifiers

- **Product** (`{product}`) is a **globally unique** slug in **kebab-case** (e.g., `raw-observations`, `precise-orbits`, `station-metadata`). It names _what_ is being exchanged.

#### 2.3.1 The Product Registry

The canonical list of products, versions, and supported supplementary aspects is maintained in the [IGS Web Services Product Registry](./products.md).

For runtime discovery, clients SHOULD use a data center's root [conformance endpoint](#51-the-root-conformance-endpoint).

### 2.4 Version node

The `{version}` segment is the **major version** of the product contract (e.g., `v1`, `v2`, `vnext`). Minor versions MUST NOT appear in the path. The same version segment is the parent of optional supplementary aspects: `/{product}/{version}/metadata`, etc.

## 3. Primary product payload and supplementary aspects

`GET /{product}/{version}` returns the **primary scientific or interchange payload** for that product. Additional aspects are **supplementary** at `GET /{product}/{version}/{aspect}`. A response MUST NOT mix aspect concerns (e.g., QA metrics inside the primary payload) unless a product-specific specification explicitly allows it.

The specification defines **standard** supplementary aspects where they apply. The set is **open**: products MAY register additional aspects (e.g., `/provenance`, `/schema`) in the Product Registry and advertise them via the conformance endpoint. Custom aspects MUST be terminal nodes under `/{product}/{version}/` and MUST NOT overload the primary payload at `/{product}/{version}`.

### 3.1 Primary product payload (`GET /{product}/{version}`)

- **Scope:** The main content clients expect from the product (observations, orbits, positions, sitelogs, etc., per product definition).
- **Format:** Defaults to columnar/binary representations (Apache Arrow) where applicable; MAY support JSON and/or legacy formats via content negotiation. For example:
  - `GET /raw-observations/v1` MAY support RINEX via `Accept: application/vnd.igs.rinex; version=4`.
  - `GET /precise-orbits/v1` MAY support SP3 via `Accept: application/vnd.igs.sp3`.
  - See [§5.3 Partial Content Negotiation Implementation](#53-partial-content-negotiation-implementation-http-406).

### 3.2 `/metadata` aspect

Returns the "Runtime Context" required to physically interpret or process the **primary payload** for the same `{product}`, `{version}`, and query filters.

- **Scope:** Equivalent in role to metadata in a file header for that product. It is **not** necessarily a replacement for long-term Sitelog/GeodesyML history products, which may be their own `{product}`.
- **Format:** Defaults to JSON.

**Examples:**

- `GET /raw-observations/v1/metadata` — antenna type, receiver firmware, etc. (RINEX-header-equivalent for the requested scope).
- `GET /precise-orbits/v1/metadata` — Analysis Center (AC), terrestrial reference frame (e.g., IGS20), time system (e.g., GPST), PCO model (e.g., igs20.atx).
- `GET /satellite-biases/v1/metadata` — AC, bias representation (e.g., OSB or DCB), clock datum reference signals, units (e.g., ns or cycles).
- `GET /ac-positions/v1/metadata` — AC processing strategy, ocean tide loading model, reference frame (e.g., `IGS20`).

### 3.3 `/availability` aspect

Returns the spatio-temporal inventory for the requested product (when applicable).

- **Scope:** Discovery and presence verification (e.g., "when did station X begin supporting multi-constellation for this product?").
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

### 3.4 `/qa`

Returns algorithmic quality control metrics and performance indicators (e.g., RMS values, algorithmic cycle-slip detection, multipath combinations).

- **Scope:** Standardized quality metrics aligned to the product.
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

## 4. Versioning Strategy

IGS Web Services employ **product-level versioning**.

The version identifier (e.g., `v1`) MUST appear as the second path segment: `/{product}/{version}`.

### 4.1 Rationale & Constraints

This architecture explicitly rejects coarse URL versioning (e.g., a single API-wide `/v1/...` prefix) that would force unrelated product contracts to move in lock-step across a federated network.

By versioning at the product level:

1. **Independent evolution:** Products can advance major versions without deprecating stable contracts elsewhere.
2. **Granular contracts:** The path `/{product}/{version}` is the unit of technical commitment for the data center.

### 4.2 Version Stability and Evolution

Each product version (e.g., `v1`) carries an explicit stability guarantee.

#### 4.2.1 Non-Breaking Changes (In-Place Updates)

Changes that do not break existing client parsing logic MAY be introduced without a new major version:

- **Optional fields:** New optional Arrow columns or new JSON keys.
- **New metadata:** Populating previously null/omitted fields in a `/metadata` response.
- **Performance optimizations:** Latency/throughput improvements without changing logical structure.

#### 4.2.2 Breaking Changes (Version Increments)

Changes that alter the contract between server and client MUST trigger a new major version (e.g., `v1` → `v2`). Examples:

- **Field removal** from the primary payload schema.
- **Type mutation** (e.g., `float64` → `timestamp(ns)`).
- **Structural reorganization:** Units, CRS, or semantics that invalidate existing clients.
- **Aspect requirement changes:** Promoting an optional supplementary aspect to required for that product.

### 4.3 The `vnext` Staging & Experimental Pattern

The IGS reserves the version identifier **`vnext`** as a sandbox for new products and for staging breaking changes.
The support for `vnext` is fully optional.

#### 4.3.1 New Product Incubation

A new product (e.g., `leo-orbits`) SHOULD debut as `…/vnext` until frozen as `v1` (or the next integer).

#### 4.3.2 Schema Evolution (Staging Breaking Changes)

When a breaking change is proposed for a stable integer version, the new schema SHOULD be offered at `vnext` for a trial period before promotion to `v2` (etc.).

#### 4.3.3 Stability Guarantee

Unlike `v1`, `v2`, …, **`vnext` has no backward-compatibility guarantee.** When stable, it is promoted to the next integer version and `vnext` is cleared for the next cycle.

## 5. Federated Implementation & Conformance

The IGS community consists of heterogeneous data centers with varying capabilities, responsibilities, and funding. The API supports staggered rollout and partial implementation.

### 5.1 The Root Conformance Endpoint

Every compliant IGS Web Service node MUST implement a discovery endpoint at the service root (`GET /`, resolved relative to the service root as defined in [§2.1](#21-service-root)).

- **Format:** JSON, aligned with OGC API-style capabilities where practical.
- **Payload:** MUST include a `conforms_to` array whose entries identify **product version contracts** the server implements. The URI for the **primary payload** contract for `{product}` `{version}` is:

  `https://igs.org/spec/api/{product}/{version}`

  Supplementary aspects, when advertised, MAY use:

  `https://igs.org/spec/api/{product}/{version}/{aspect}`

  (Exact URI prefix is illustrative; the IGS SHALL publish stable canonical URIs.)

**Example payload:**

```json
{
  "title": "Example Data Center IGS Web Services",
  "conforms_to": [
    "https://igs.org/spec/api/raw-observations/v1",
    "https://igs.org/spec/api/ac-positions/v1",
    "https://igs.org/spec/api/high-rate-positions/vnext"
  ]
}
```

- **Client Logic:** Client SHOULD poll this endpoint to map the capabilities of a specific data center before initiating bulk data requests.

- **Request limits (optional):** The payload MAY include a `limits` object advertising per-contract constraints so clients can plan fan-out (see [§7.1](#71-advertising-limits)).

### 5.2 Partial Aspect Implementation (HTTP 501)

A data center MAY implement `GET /{product}/{version}` without implementing every supplementary aspect for that product.

If a client requests a **registered** supplementary aspect that the center does not implement (e.g., `/qa`), the server MUST return **`501 Not Implemented`**.

- **Note:** `501` means the path is valid under IGS rules but not implemented here. **`404 Not Found`** means the product version (or entire product) is not offered—see below.

If the client requests an **unknown** path (e.g., typo in `{product}` or `{version}`), the server SHOULD return **`404 Not Found`**.

### 5.3 Partial Content Negotiation Implementation (HTTP 406)

A data center MAY implement a product or aspect without supporting all possible output representations (or output representation versions).

If the client requests an **unsupported** representation via `Accept` for a resource, the server MUST return **`406 Not Acceptable`**.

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

Large temporal windows or many stations can exceed what a single response can carry. The API does **not** rely on server-driven cursor pagination for the primary payload; clients **decompose** requests using advertised limits and **merge** results (e.g. Apache Arrow tables) locally.

### 7.1 Advertising limits

Servers SHOULD advertise applicable limits in the root **`GET /`** response alongside `conforms_to`, so clients can compute fan-out without probing.

- **Shape:** An optional top-level member **`limits`**: an object whose keys are **the same URIs** as entries in `conforms_to` (primary or aspect URIs), and whose values are objects with **product-defined** limit fields (e.g. `max_epochs`, `max_stations`).

**Example (illustrative):**

```json
{
  "title": "Example Data Center IGS Web Services",
  "conforms_to": ["https://igs.org/spec/api/raw-observations/v1"],
  "limits": {
    "https://igs.org/spec/api/raw-observations/v1": {
      "max_epochs": 115200,
      "max_stations": 1
    }
  }
}
```

Only contracts listed in `conforms_to` need corresponding `limits` entries; omitted keys mean limits are unspecified or left to implementation documentation.

### 7.2 Request too large (`413`)

If a request exceeds an **advertised** limit or an implementation’s **hard** cap, the server SHOULD return **`413 Payload Too Large`**.

The response body SHOULD be Problem Details ([§6](#6-error-responses-rfc-9457)) and SHOULD include enough `detail` (and optional extension members) for the client to adjust the request (e.g. which limit was exceeded and its maximum).

### 7.3 Client responsibilities

Clients that request **large** time ranges or **many** stations SHOULD:

1. Read **`limits`** from `GET /` for the relevant `conforms_to` URI.
2. Split work into **parallel** `GET` requests to `/{product}/{version}` (and aspects if needed) that respect those limits.
3. **Merge** responses deterministically (e.g. concatenate Arrow streams, sort or deduplicate per product rules).

This pattern is **client-side fan-out**; servers are not required to implement internal pagination or “next page” links for the primary payload.
