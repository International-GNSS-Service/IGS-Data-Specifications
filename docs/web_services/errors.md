# Error Responses (RFC 9457)

When a server returns a **response body** for a **4xx** or **5xx** error, it SHOULD use **Problem Details for HTTP APIs** ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)).

## Problem Details Envelope

- **Content-Type:** `application/problem+json` (unless content negotiation yields another registered Problem Details media type).
- **Members** (RFC 9457): `type` (URI), `title` (string), `status` (integer, same as HTTP status). `detail` and `instance` SHOULD be set when they improve client or operator diagnostics.

The `type` URI SHOULD identify a stable problem category (e.g. under a future `https://igs.org/problems/` namespace). Problem categories specific to a vendor extension SHOULD use a `type` URI in the defining organization's namespace (e.g. `https://example.org/problems/...`), and vendor-defined extension members SHOULD be grouped in a single object member named `ext_{vendor}`. Clients MAY treat unknown `type` values as generic errors and MUST ignore unknown members.

## Validation Failures (`422`)

For **`422 Unprocessable Content`** (e.g. invalid or conflicting query parameters), the Problem Details object SHOULD include an extension member **`errors`**: an array of objects, each with:

| Member     | Required | Description                                                                                           |
| :--------- | :------- | :---------------------------------------------------------------------------------------------------- |
| `message`  | Yes      | Human-readable explanation.                                                                           |
| `location` | Yes      | Where the error applies (e.g. `query.station_id`, or a JSON Pointer if a request body is used later). |
| `value`    | No       | Submitted value, if safe and useful to echo; omit for secrets or huge input.                          |

The `location` field is an IGS extension; RFC 9457 permits additional members.

Unrecognized vendor-defined query parameters (names beginning with `ext_`), and unrecognized `ext_` values in `properties`, from other organizations are not validation failures: servers MUST ignore them rather than return `422`. An unrecognized parameter or value that carries the server's own vendor token SHOULD be rejected with `422` (see [Vendor-Defined Query Parameters](routing.md#vendor-defined-query-parameters)).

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
