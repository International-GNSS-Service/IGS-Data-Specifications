# Vendor Identifiers

A **vendor token** (`{vendor}`) identifies the organization that defines a non-standard extension: a vendor-defined product, aspect, query parameter, or schema field (see [Vendor-Defined Products and Aspects](../web_services/routing.md#vendor-defined-products-and-aspects) and [Schema Extensibility](../schemas/README.md#schema-extensibility)). It keeps extensions defined independently by different data centers from colliding with each other or with canonical IGS names.

- **Format:** Two to sixteen lower-case ASCII letters and digits, beginning with a letter, matching the regex `[a-z][a-z0-9]{1,15}`. Hyphens and underscores are not permitted, so the token is always the text between the `ext-` (or `ext_`) prefix and the next separator or the end of the name.
- **Registration:** Tokens are registered with the IGS in the table below, through a change to this specification. An organization MUST NOT use a token registered to another organization.
- **Immutability:** A registered token is never reassigned, even if the organization stops using it.

## Registered Vendor Tokens

| `{vendor}` | Organization                         |
| ---------- | ------------------------------------ |
| `es`       | EarthScope                           |
| `gfz`      | GFZ Helmholtz Centre for Geosciences |

## Reserved Prefixes

Names beginning with `ext-` (kebab-case contexts: products, aspects) or `ext_` (snake_case contexts: query parameters, schema fields) are reserved for vendor extensions. Canonical IGS products, aspects, query parameters, and schema fields MUST NOT use these prefixes.
