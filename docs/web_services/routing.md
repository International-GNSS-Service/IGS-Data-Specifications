# Routing

All compliant IGS web services MUST structure request URIs according to the rules below. Dynamic path variables (e.g., `/{station_id}`) are explicitly forbidden in the URI path to prevent routing collisions and schema polymorphism. All spatial, temporal, provenance, and subsetting filters MUST be expressed via URL query parameters.

## Service Root

All paths in this specification are **relative to a service root URL**. A compliant implementation MAY be deployed at a bare (sub)domain or mounted under an arbitrary sub-path prefix. Both of the following are valid deployments:

- `https://igsws.example.com` — service root is the bare domain; `raw-observations/v1` is reached at `https://igsws.example.com/raw-observations/v1`.
- `https://example.com/igs-ws` — service root is a sub-path; `raw-observations/v1` is reached at `https://example.com/igs-ws/raw-observations/v1`.

Wherever this specification writes a path such as `/{product}/{version}`, that path is resolved **relative to the service root**. Clients MUST resolve these paths against the service root URL rather than assuming they are absolute paths on the host.

Deployments SHOULD publish their service root URL through out-of-band channels (e.g., registry entries, documentation). The conformance endpoint (`GET /conformance`, see [Conformance](conformance.md#the-conformance-endpoint)) is the in-band means for clients to verify and discover a service's capabilities once the root URL is known.

## Canonical Path Structure

| URI pattern                         | Role                                                                                                                                                                                        |
| :---------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `GET /{product}/{version}`          | **Primary payload** for that product and major version. This is the normative interchange for the product (e.g., Apache Arrow, JSON, GeodesyML, or legacy formats negotiated via `Accept`). |
| `GET /{product}/{version}/{aspect}` | **Supplementary aspect** (optional per product): metadata, availability, QA, or other registered aspects. Aspects are defined per product in the [Product Schemas](../schemas/README.md).   |

**Examples:**

- `GET /raw-observations/v1` — observation stream (default Arrow; RINEX, etc. per content negotiation).
- `GET /raw-observations/v1/metadata` — runtime context for interpreting that payload (e.g., RINEX-header-equivalent fields).
- `GET /raw-observations/v1/availability` — returns the spatio-temporal constellation/satellite/signal coverage of the raw observations.
- `GET /raw-observations/v1/qa` — provides quality assessment metrics or reports for the delivered product (e.g., MP1/2, SNR statistics).
- `GET /station-metadata/v1` — station sitelog / GeodesyML (or negotiated representation).

## Product Identifiers

- **Product** (`{product}`) is a **globally unique** slug in **kebab-case** (e.g., `raw-observations`, `precise-orbits`, `station-metadata`). It names _what_ is being exchanged.

### Product Specifications

Each product's versions and supplementary aspects are defined in its own specification. [Product Schemas](../schemas/README.md) indexes the available product specifications.

For runtime discovery, clients SHOULD use a data center's [conformance endpoint](conformance.md#the-conformance-endpoint).

## Version Node

The `{version}` segment is the **major version** of the product contract (e.g., `v1`, `v2`, `vnext`). Minor versions MUST NOT appear in the path. The same version segment is the parent of optional supplementary aspects: `/{product}/{version}/metadata`, etc.

## Primary Product Payload and Supplementary Aspects

`GET /{product}/{version}` returns the **primary scientific or interchange payload** for that product. Additional aspects are **supplementary** at `GET /{product}/{version}/{aspect}`. A response MUST NOT mix aspect concerns (e.g., QA metrics inside the primary payload) unless a product-specific specification explicitly allows it.

The specification defines **standard** supplementary aspects where they apply. The set is **open**: products MAY register additional aspects (e.g., `/provenance`, `/schema`) in the product specifications and advertise them via the conformance endpoint. Custom aspects MUST be terminal nodes under `/{product}/{version}/` and MUST NOT overload the primary payload at `/{product}/{version}`.

### Primary Product Payload (`GET /{product}/{version}`)

- **Scope:** The main content clients expect from the product (observations, orbits, positions, sitelogs, etc., per product definition).
- **Format:** Defaults to columnar/binary representations (Apache Arrow) where applicable; MAY support JSON and/or legacy formats via content negotiation. For example:
  - `GET /raw-observations/v1` MAY support RINEX via `Accept: application/vnd.igs.rinex; version=4`.
  - `GET /precise-orbits/v1` MAY support SP3 via `Accept: application/vnd.igs.sp3`.
  - See [Partial Content Negotiation](conformance.md#partial-content-negotiation-implementation-http-406).

### `/metadata` Aspect

Returns the "Runtime Context" required to physically interpret or process the **primary payload** for the same `{product}`, `{version}`, and query filters.

- **Scope:** Equivalent in role to metadata in a file header for that product. It is **not** necessarily a replacement for long-term Sitelog/GeodesyML history products, which may be their own `{product}`.
- **Format:** Defaults to JSON.

**Examples:**

- `GET /raw-observations/v1/metadata` — antenna type, receiver firmware, etc. (RINEX-header-equivalent for the requested scope).
- `GET /precise-orbits/v1/metadata` — Analysis Center (AC), terrestrial reference frame (e.g., IGS20), time system (e.g., GPST), PCO model (e.g., igs20.atx).
- `GET /satellite-biases/v1/metadata` — AC, bias representation (e.g., OSB or DCB), clock datum reference signals, units (e.g., ns or cycles).
- `GET /ac-positions/v1/metadata` — AC processing strategy, ocean tide loading model, reference frame (e.g., `IGS20`).

### `/availability` Aspect

Returns the spatio-temporal inventory for the requested product (when applicable).

- **Scope:** Discovery and presence verification (e.g., "when did station X begin supporting multi-constellation for this product?").
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

### `/qa` Aspect

Returns algorithmic quality control metrics and performance indicators (e.g., RMS values, algorithmic cycle-slip detection, multipath combinations).

- **Scope:** Standardized quality metrics aligned to the product.
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.
