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

## Partial Aspect Implementation (HTTP 501)

A data center MAY implement `GET /{product}/{version}` without implementing every supplementary aspect for that product.

If a client requests a **registered** supplementary aspect that the center does not implement (e.g., `/qa`), the server MUST return **`501 Not Implemented`**.

- **Note:** `501` means the path is valid under IGS rules but not implemented here. **`404 Not Found`** means the product version (or entire product) is not offered—see below.

If the client requests an **unknown** path (e.g., typo in `{product}` or `{version}`), the server SHOULD return **`404 Not Found`**.

## Partial Content Negotiation Implementation (HTTP 406)

A data center MAY implement a product or aspect without supporting all possible output representations (or output representation versions).

If the client requests an **unsupported** representation via `Accept` for a resource, the server MUST return **`406 Not Acceptable`**.

This page defines **when** federated deployments use particular status codes (`404`, `406`, `501`). Parameter validation failures use **`422`** ([Validation failures](errors.md#validation-failures-422)). **How** error information is carried in response bodies (when a body is sent) is specified in [Error responses](errors.md).
