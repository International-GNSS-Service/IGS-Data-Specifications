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

### Observations products

The raw physics of GNSS signals as recorded by the receiver hardware.

| Product            | Status  | Supplementary aspects            | Description                                                       |
| :----------------- | :------ | :------------------------------- | :---------------------------------------------------------------- |
| `raw-observations` | `vnext` | `metadata`, `availability`, `qa` | High-fidelity RF measurements and receiver-reported health flags. |

### Orbit products

The spatial state, timing, and relative geometry of the satellite constellation.

| Product                | Version | Supplementary aspects | Description                                                              |
| :--------------------- | :------ | :-------------------- | :----------------------------------------------------------------------- |
| `precise-orbits`       | planned | `metadata`            | Post-processed state vectors and clock corrections (typ. 15 min / 30 s). |
| `broadcast-ephemeris`  | planned | —                     | Broadcast ephemeris and clocks from nav messages.                        |
| `satellite-geometry`   | planned | `metadata`            | Geocentric X,Y,Z and satellite clocks at requested epochs.               |
| `topocentric-geometry` | planned | —                     | Azimuth, elevation, slant range from a defined origin to satellite(s).   |

### Bias products

Hardware-specific signal delays for high-precision carrier-phase processing.

| Product            | Version | Supplementary aspects | Description                     |
| :----------------- | :------ | :-------------------- | :------------------------------ |
| `satellite-biases` | planned | `metadata`            | Satellite OSB/DCB-style delays. |
| `receiver-biases`  | planned | `metadata`            | Station/receiver chain delays.  |

### Position products

Terrestrial coordinates of ground-based tracking stations.

| Product               | Version | Supplementary aspects            | Description                             |
| :-------------------- | :------ | :------------------------------- | :-------------------------------------- |
| `ac-positions`        | planned | `metadata`                       | Daily AC network solutions.             |
| `high-rate-positions` | planned | `availability`, `metadata`, `qa` | ~1 Hz kinematic coordinates (e.g. PPP). |

### Velocity products

Rates of change of station coordinates.

| Product                 | Version | Supplementary aspects            | Description                                      |
| :---------------------- | :------ | :------------------------------- | :----------------------------------------------- |
| `tdcp-velocities`       | planned | `availability`, `metadata`, `qa` | TDCP-derived velocities.                         |
| `trajectory-velocities` | planned | `metadata`                       | Long-term rate models from position time-series. |

## Changelog

- 2026-04-04 initial product registry draft
