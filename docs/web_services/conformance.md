# Federated Implementation & Conformance

The IGS community consists of heterogeneous data centers with varying capabilities, responsibilities, and funding. The API supports staggered rollout and partial implementation.

## The Conformance Endpoint

Every compliant IGS Web Services node MUST implement `GET /conformance` (relative to the service root, per [Service Root](routing.md#service-root)).

- **Format:** `application/json`.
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

- **Client usage:** Clients SHOULD query this endpoint to determine the capabilities of a data center before issuing bulk data requests.

- **Request limits (optional):** The payload MAY include a `limits` object advertising per-contract constraints so clients can plan fan-out (see [Advertising limits](request-limits.md#advertising-limits)).

## Vendor Extensions

Vendor-defined products and aspects (see [Vendor-Defined Products and Aspects](routing.md#vendor-defined-products-and-aspects)) MUST be advertised in `conforms_to`, using URIs in a namespace controlled by the defining organization rather than the IGS namespace:

- `https://{vendor-domain}/spec/api/x-{vendor}-{product}/{version}` for a vendor-defined product.
- `https://{vendor-domain}/spec/api/x-{vendor}-{product}/{version}/{aspect}` for an aspect of a vendor-defined product.
- `https://{vendor-domain}/spec/api/{product}/{version}/x-{vendor}-{aspect}` for a vendor-defined aspect of a canonical product.

The URI SHOULD resolve to documentation of the extension, including the query parameters it accepts. A vendor-defined query parameter is documented by the contract it applies to; when it applies to a canonical contract, it is documented by a vendor-defined aspect URI or by the data center's own documentation.

A vendor-defined contract MAY have an entry in `limits`, keyed by its `conforms_to` URI, with fields defined by the extension.

**Example payload:**

```json
{
  "title": "Example Data Center IGS Web Services",
  "conforms_to": [
    "https://igs.org/spec/api/raw-observations/v1",
    "https://example.org/spec/api/raw-observations/v1/x-example-tracking-status",
    "https://example.org/spec/api/x-example-tdcp/v1",
    "https://example.org/spec/api/x-example-tdcp/v1/metadata"
  ],
  "limits": {
    "https://igs.org/spec/api/raw-observations/v1": {
      "max_epochs": 115200,
      "max_stations": 1
    },
    "https://example.org/spec/api/x-example-tdcp/v1": {
      "max_epochs": 86400,
      "max_stations": 10
    }
  }
}
```

Clients MUST ignore `conforms_to` entries and `limits` keys they do not recognize.

## Partial Aspect Implementation (HTTP 501)

A data center MAY implement `GET /{product}/{version}` without implementing every supplementary aspect for that product.

If a client requests a **registered** supplementary aspect that the center does not implement (e.g., `/qa`), the server MUST return **`501 Not Implemented`**.

- **Note:** `501` means the path is valid under IGS rules but not implemented here. **`404 Not Found`** means the product version (or entire product) is not offered—see below.

If the client requests an **unknown** path (e.g., typo in `{product}` or `{version}`, or a vendor-defined product or aspect the center does not offer), the server SHOULD return **`404 Not Found`**.

## Partial Content Negotiation Implementation (HTTP 406)

A data center MAY implement a product or aspect without supporting all possible output representations (or output representation versions).

If the client requests an **unsupported** representation via `Accept` for a resource, the server MUST return **`406 Not Acceptable`**.

This page defines **when** federated deployments use particular status codes (`404`, `406`, `501`). Parameter validation failures use **`422`** ([Validation failures](errors.md#validation-failures-422)). **How** error information is carried in response bodies (when a body is sent) is specified in [Error responses](errors.md).
