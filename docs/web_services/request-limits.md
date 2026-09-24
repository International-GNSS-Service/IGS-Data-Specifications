# Request Limits and Client Request Fan-out

Large temporal windows or many stations can exceed what a single response can carry. The API does **not** rely on server-driven cursor pagination for the primary payload; clients **decompose** requests using advertised limits and **merge** results (e.g. Apache Arrow tables) locally.

## Advertising Limits

Servers SHOULD advertise applicable limits in the **`GET /conformance`** response alongside `conforms_to`, so clients can compute fan-out without probing.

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

## Request Too Large (`413`)

If a request exceeds an **advertised** limit or an implementation’s **hard** cap, the server SHOULD return **`413 Payload Too Large`**.

The response body SHOULD be Problem Details ([Error responses](errors.md)) and SHOULD include enough `detail` (and optional extension members) for the client to adjust the request (e.g. which limit was exceeded and its maximum).

## Client Responsibilities

Clients that request **large** time ranges or **many** stations SHOULD:

1. Read **`limits`** from `GET /conformance` for the relevant `conforms_to` URI.
2. Split work into **parallel** `GET` requests to `/{product}/{version}` (and aspects if needed) that respect those limits.
3. **Merge** responses deterministically (e.g. concatenate Arrow streams, sort or deduplicate per product rules).

This pattern is **client-side fan-out**; servers are not required to implement internal pagination or “next page” links for the primary payload.
