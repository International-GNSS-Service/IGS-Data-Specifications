# Authentication

IGS Web Services are deployed by independent data centers with varying access policies. Authentication is **optional at the protocol level** but **MAY be required** by any implementation for product endpoints.

When authentication is enabled, services MUST use **OAuth 2.0** ([RFC 6749](https://www.rfc-editor.org/rfc/rfc6749.html)) access tokens presented as **Bearer tokens** ([RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html)).

The `GET /conformance` endpoint SHOULD remain publicly accessible so clients can discover capabilities without credentials.

Individual product endpoints MAY require a valid token.

## Bearer Token Requests

Clients authenticate by sending the access token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

Servers MUST reject missing or invalid tokens on protected endpoints with **`401 Unauthorized`**. The response SHOULD use [Problem Details](errors.md) and MAY include a `WWW-Authenticate` header per RFC 6750.

## Obtaining Access Tokens

Each data center operates its own authorization server. Clients MUST obtain tokens from the authorization server documented by that deployment.

Implementations SHOULD support at least one of:

| Grant type                                                                          | Typical use                                                                                              |
| ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| **Client Credentials**                                                              | Machine-to-machine sync agents, pipelines, and bulk data clients                                         |
| **Authorization Code** (with PKCE)                                                  | Interactive user access through a browser or native application                                          |
| **Device Authorization** ([RFC 8628](https://www.rfc-editor.org/rfc/rfc8628.html)) | Interactive user access from CLIs and headless environments, where the user signs in on a separate device |

Token scope, audience, and lifetime policies are deployment-specific.

## Token Validation

Resource servers MUST validate access tokens before serving protected resources. At minimum, validation MUST confirm:

1. The token signature and issuer (via the authorization server's JWKS or introspection endpoint).
2. The token has not expired (with optional grace period).
3. The token audience (if present) includes this service.

Implementations MAY additionally enforce scopes or roles mapped to product access.

## Error Responses

| Status | Condition                                                                  |
| ------ | -------------------------------------------------------------------------- |
| `401`  | Missing, expired, or invalid Bearer token on a protected endpoint          |
| `403`  | Valid token but insufficient scope or policy denies the requested resource |

Both SHOULD return Problem Details ([Error responses](errors.md)). For `401`, the `WWW-Authenticate` header SHOULD indicate `Bearer` and, when applicable, the `error` and `error_description` parameters from RFC 6750.

**Example (illustrative):**

```json
{
  "type": "https://igs.org/problems/unauthorized",
  "title": "Unauthorized",
  "status": 401,
  "detail": "Access token is missing or invalid."
}
```
