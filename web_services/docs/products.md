# IGS Web Services Product Registry

This document is the canonical registry of IGS Web Services products, versions, and supplementary aspects.

## URL scheme

- **Primary product payload:** `GET /{product}/{version}`
- **Supplementary product aspects:** `GET /{product}/{version}/{aspect}` — e.g. `/metadata`, `/availability`, `/qa`, or product-specific registered aspects.

See also: [core.md](core.md) for an overview of the core IGS Web Services concepts.

## Products

Subsections group related products for readability. **Aspects** columns list **supplementary** aspects only (not the primary product endpoint at `/{product}/{version}`).

### Station metadata

Station sitelogs, GeodesyML, and related reference information for ground stations (hardware, location, and history), distinct from time-series observation or position products.

| Product            | Version | Supplementary aspects | Description                                                                 |
| :----------------- | :------ | :-------------------- | :-------------------------------------------------------------------------- |
| `station-metadata` | planned | —                     | Sitelog / GeodesyML (or negotiated interchange) for station reference data. |

### Observation products

The raw measurements of GNSS signals as recorded by the receiver hardware.

| Product            | Status  | Supplementary aspects | Description                                                       |
| :----------------- | :------ | :-------------------- | :---------------------------------------------------------------- |
| `raw-observations` | `vnext` | `availability`        | High-fidelity RF measurements and receiver-reported health flags. |
