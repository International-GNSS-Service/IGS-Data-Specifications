# Routing

All compliant IGS web services MUST structure request URIs according to the rules below. Dynamic path variables (e.g., `/{station_id}`) are explicitly forbidden in the URI path to prevent routing collisions and schema polymorphism. All spatial, temporal, provenance, and subsetting filters MUST be expressed via URL query parameters.

## Service Root

All paths in this specification are **relative to a service root URL**. A compliant implementation MAY be deployed at a bare (sub)domain or mounted under an arbitrary sub-path prefix. Both of the following are valid deployments:

- `https://igsws.example.com` — service root is the bare domain; `observations/v1` is reached at `https://igsws.example.com/observations/v1`.
- `https://example.com/igs-ws` — service root is a sub-path; `observations/v1` is reached at `https://example.com/igs-ws/observations/v1`.

Wherever this specification writes a path such as `/{product}/{version}`, that path is resolved **relative to the service root**. Clients MUST resolve these paths against the service root URL rather than assuming they are absolute paths on the host.

Deployments SHOULD publish their service root URL through out-of-band channels (e.g., registry entries, documentation). The conformance endpoint (`GET /conformance`, see [Conformance](conformance.md#the-conformance-endpoint)) is the in-band means for clients to verify and discover a service's capabilities once the root URL is known.

## Canonical Path Structure

| URI pattern                         | Role                                                                                                                                                                                        |
| :---------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `GET /{product}/{version}`          | **Primary payload** for that product and major version. This is the normative interchange for the product (e.g., Apache Arrow, JSON, GeodesyML, or legacy formats negotiated via `Accept`). |
| `GET /{product}/{version}/{aspect}` | **Supplementary aspect** (optional per product): metadata, availability, QA, or other registered aspects. Aspects are defined per product in the [Product Schemas](../schemas/README.md).   |

**Examples:**

- `GET /observations/v1` — observation stream (default Arrow; RINEX, etc. per content negotiation).
- `GET /observations/v1/metadata` — runtime context for interpreting that payload (e.g., RINEX-header-equivalent fields).
- `GET /observations/v1/station-availability` — returns the spatio-temporal coverage of the observations per station and time bin; finer grains are served by `constellation-availability`, `satellite-availability`, `signal-availability`, and `satellite-signal-availability`.
- `GET /observations/v1/qa` — provides quality assessment metrics or reports for the delivered product (e.g., MP1/2, SNR statistics).
- `GET /station-metadata/v1` — station sitelog / GeodesyML (or negotiated representation).

## Product Identifiers

- **Product** (`{product}`) is a **globally unique** slug in **kebab-case** (e.g., `observations`, `precise-orbits`, `station-metadata`). It names _what_ is being exchanged.
- Products not defined by this specification use the reserved `ext-{vendor}-` prefix (see [Vendor-Defined Products and Aspects](#vendor-defined-products-and-aspects)).

### Product Specifications

Each product's versions and supplementary aspects are defined in its own specification. [Product Schemas](../schemas/README.md) indexes the available product specifications.

For runtime discovery, clients SHOULD use a data center's [conformance endpoint](conformance.md#the-conformance-endpoint).

## Version Node

The `{version}` segment is the **major version** of the product contract (e.g., `v1`, `v2`, `vnext`). Minor versions MUST NOT appear in the path. The same version segment is the parent of optional supplementary aspects: `/{product}/{version}/metadata`, etc.

## Primary Product Payload and Supplementary Aspects

`GET /{product}/{version}` returns the **primary scientific or interchange payload** for that product. Additional aspects are **supplementary** at `GET /{product}/{version}/{aspect}`. A response MUST NOT mix aspect concerns (e.g., QA metrics inside the primary payload) unless a product-specific specification explicitly allows it.

The specification defines **standard** supplementary aspects where they apply. The set is **open**: products MAY register additional aspects (e.g., `/provenance`, `/schema`) in the product specifications and advertise them via the conformance endpoint. Custom aspects MUST be terminal nodes under `/{product}/{version}/` and MUST NOT overload the primary payload at `/{product}/{version}`. Aspects that a data center offers without registering them in the product specification are vendor-defined aspects (see [Vendor-Defined Products and Aspects](#vendor-defined-products-and-aspects)).

### Primary Product Payload (`GET /{product}/{version}`)

- **Scope:** The main content clients expect from the product (observations, orbits, positions, sitelogs, etc., per product definition).
- **Format:** Defaults to columnar/binary representations (Apache Arrow) where applicable; MAY support JSON and/or legacy formats via content negotiation. For example:
  - `GET /observations/v1` MAY support RINEX via `Accept: application/vnd.igs.rinex; version=4`.
  - `GET /precise-orbits/v1` MAY support SP3 via `Accept: application/vnd.igs.sp3`.
  - See [Partial Content Negotiation](conformance.md#partial-content-negotiation-implementation-http-406).

### `/metadata` Aspect

Returns the "Runtime Context" required to physically interpret or process the **primary payload** for the same `{product}`, `{version}`, and query filters.

- **Scope:** Equivalent in role to metadata in a file header for that product. It is **not** necessarily a replacement for long-term Sitelog/GeodesyML history products, which may be their own `{product}`.
- **Format:** Defaults to JSON.

**Examples:**

- `GET /observations/v1/metadata` — antenna type, receiver firmware, etc. (RINEX-header-equivalent for the requested scope).
- `GET /precise-orbits/v1/metadata` — Analysis Center (AC), terrestrial reference frame (e.g., IGS20), time system (e.g., GPST), PCO model (e.g., igs20.atx).
- `GET /satellite-biases/v1/metadata` — AC, bias representation (e.g., OSB or DCB), clock datum reference signals, units (e.g., ns or cycles).
- `GET /ac-positions/v1/metadata` — AC processing strategy, ocean tide loading model, reference frame (e.g., `IGS20`).

### `/{grain}-availability` Aspects

Return the spatio-temporal availability of the requested product (when applicable). A product registers one availability aspect per grain, named after the grain, `/{grain}-availability` (e.g., `/observations/v1/station-availability` or `/observations/v1/satellite-signal-availability`), each serving that grain's tables at a requested bin duration.

- **Scope:** Discovery and presence verification (e.g., "when did station X begin supporting multi-constellation for this product?").
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

### `/qa` Aspect

Returns algorithmic quality control metrics and performance indicators (e.g., RMS values, algorithmic cycle-slip detection, multipath combinations).

- **Scope:** Standardized quality metrics aligned to the product.
- **Format:** Defaults to columnar/binary representations (Apache Arrow) but MAY support JSON via content negotiation.

## Vendor-Defined Products and Aspects

A data center MAY offer products, aspects, and query parameters that this specification does not define, such as local research products, supplementary metadata, or candidates for future standardization. These **vendor extensions** use a reserved prefix and the data center's registered vendor token (`{vendor}`, see [Vendor Identifiers](../conventions/vendor-identifiers.md)), so extensions from different data centers never collide with each other or with canonical names.

| URI pattern                                      | Role                                              |
| :----------------------------------------------- | :------------------------------------------------ |
| `GET /ext-{vendor}-{product}/{version}`          | Primary payload of a vendor-defined product.      |
| `GET /ext-{vendor}-{product}/{version}/{aspect}` | Supplementary aspect of a vendor-defined product. |
| `GET /{product}/{version}/ext-{vendor}-{aspect}` | Vendor-defined aspect of a canonical product.     |

**Examples:**

- `GET /ext-example-tdcp/v1` — a vendor-defined product offered by a data center with the vendor token `example`.
- `GET /ext-example-tdcp/v1/metadata` — the standard `/metadata` aspect of a vendor-defined product.
- `GET /observations/v1/ext-example-tracking-status` — a vendor-defined aspect of the canonical `observations` product.

### Rules

- **Prefix:** Vendor-defined products and vendor-defined aspects of canonical products MUST be named `ext-{vendor}-{name}`, where `{name}` is kebab-case. Aspects of a vendor-defined product need no prefix, because the product is already in the vendor's namespace.
- **Standard aspect semantics:** A vendor-defined product that offers an aspect with a standard name (`/metadata`, `/availability`, `/qa`) MUST give it the semantics this specification defines for that aspect.
- **Same contract as canonical products:** Vendor extensions MUST follow every other rule of this specification, including:
  - Major versioning in the path (`v1`, `v2`, `vnext`; see [Versioning](versioning.md)).
  - Query parameters instead of path variables for all filters.
  - [Authentication](auth.md) with OAuth 2.0 Bearer tokens, when authentication is required.
  - [Problem Details](errors.md) for error response bodies.
  - The default and negotiated representations (e.g., Apache Arrow, JSON) described under [Primary Product Payload and Supplementary Aspects](#primary-product-payload-and-supplementary-aspects).
- **Discovery:** Vendor extensions MUST be advertised in the conformance endpoint (see [Vendor Extensions in Conformance](conformance.md#vendor-extensions)).
- **No overloading:** A vendor-defined aspect MUST NOT change the content or semantics of the canonical primary payload or of any canonical aspect.
- **Unknown extensions:** A request for a vendor-defined product or aspect that a data center does not offer is a request for an unknown path, and the server SHOULD return `404 Not Found` (see [Conformance](conformance.md#partial-aspect-implementation-http-501)). `501 Not Implemented` is reserved for aspects registered in a product specification.

### Vendor-Defined Query Parameters

A data center MAY accept query parameters on any product or aspect, canonical or vendor-defined, beyond those its specification defines.

- **Naming:** Vendor-defined query parameters MUST be named `ext_{vendor}_{name}`, where `{name}` is snake_case. Parameters defined by the specification of a vendor-defined product need no prefix.
- **Other vendors' parameters are ignored:** Servers MUST ignore query parameters beginning with `ext_` that they do not recognize and that do not carry a vendor token registered to their own organization, and MUST NOT reject the request with `422 Unprocessable Content` because of them. A client can therefore send the same request to every data center in the federation.
- **Own parameters are validated:** A server that recognizes a vendor-defined parameter MUST validate it like any other parameter and return `422` for invalid values (see [Validation Failures](errors.md#validation-failures-422)). A server SHOULD also return `422` for an unrecognized parameter that carries its own organization's vendor token (e.g., a misspelled parameter name), because no other data center defines parameters in that namespace.
- **Vendor fields in `properties`:** A product's `properties` parameter accepts `ext_{vendor}` and `ext_{vendor}.{name}` values, which select vendor-defined fields (see [Schema Extensibility](../schemas/README.md#schema-extensibility)), in addition to the values its specification allows. The same rules apply to these values as to parameter names: servers MUST ignore unrecognized values that do not carry their own organization's vendor token, and SHOULD return `422` for unrecognized values that do.
- **No required parameters:** Vendor-defined parameters MUST be optional. A canonical product or aspect MUST return a conforming response when no vendor-defined parameters are sent.

> [!WARNING]
> Because unrecognized vendor parameters are ignored, a vendor-defined filter has no effect at a data center that does not support it, and the response MAY cover more data than the client asked for. Clients SHOULD check the [conformance endpoint](conformance.md#vendor-extensions) before relying on a vendor-defined parameter to narrow results.
