# Versioning Strategy

IGS Web Services employ **product-level versioning**.

The version identifier (e.g., `v1`) MUST appear as the second path segment: `/{product}/{version}`.

## Rationale & Constraints

This architecture explicitly rejects coarse URL versioning (e.g., a single API-wide `/v1/...` prefix) that would force unrelated product contracts to move in lock-step across a federated network.

By versioning at the product level:

1. **Independent evolution:** Products can advance major versions without deprecating stable contracts elsewhere.
2. **Granular contracts:** The path `/{product}/{version}` is the unit of technical commitment for the data center.

## Version Stability and Evolution

Each product version (e.g., `v1`) carries an explicit stability guarantee.

### Non-Breaking Changes (In-Place Updates)

Changes that do not break existing client parsing logic MAY be introduced without a new major version:

- **Optional fields:** New optional Arrow columns or new JSON keys.
- **New metadata:** Populating previously null/omitted fields in a `/metadata` response.
- **Performance optimizations:** Latency/throughput improvements without changing logical structure.

### Breaking Changes (Version Increments)

Changes that alter the contract between server and client MUST trigger a new major version (e.g., `v1` → `v2`). Examples:

- **Field removal** from the primary payload schema.
- **Type mutation** (e.g., `float64` → `timestamp(ns)`).
- **Structural reorganization:** Units, CRS, or semantics that invalidate existing clients.
- **Aspect requirement changes:** Promoting an optional supplementary aspect to required for that product.

## The `vnext` Staging & Experimental Pattern

The IGS reserves the version identifier **`vnext`** as a sandbox for new products and for staging breaking changes.
The support for `vnext` is fully optional.

### New Product Incubation

A new product (e.g., `leo-orbits`) SHOULD debut as `…/vnext` until frozen as `v1` (or the next integer).

### Schema Evolution (Staging Breaking Changes)

When a breaking change is proposed for a stable integer version, the new schema SHOULD be offered at `vnext` for a trial period before promotion to `v2` (etc.).

### Stability Guarantee

Unlike `v1`, `v2`, …, **`vnext` has no backward-compatibility guarantee.** When stable, it is promoted to the next integer version and `vnext` is cleared for the next cycle.
