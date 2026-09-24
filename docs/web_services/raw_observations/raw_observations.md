# Raw Observations Endpoint

**Product:** `raw-observations` · **Path:** `GET /raw-observations/v1`

## Overview

The primary product endpoint for the `raw-observations` product returns GNSS measurement data for a single station and time window. It is the normative interchange for high-fidelity RF measurements and receiver-reported health flags.

Responses default to Apache Arrow IPC (columnar streaming). Clients MAY request Apache Parquet or RINEX (versions 2, 3, or 4) via the HTTP `Accept` header.

## Endpoint

```
GET /{service-root}/raw-observations/v1
```

All filtering is via query parameters. Dynamic path variables are not permitted (see [Routing Protocol](../routing.md)).

## Authentication

This endpoint requires a valid OAuth 2.0 Bearer token (see [Authentication](../auth.md)).

## Query Parameters

| Parameter        | Type              | Required | Description                                                                                                                                                                                                                                              |
| ---------------- | ----------------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `station_id`     | string            | Yes      | Nine-character IGS station identifier (e.g., `ALGO00CAN`)                                                                                                                                                                                                |
| `session_id`     | string            | Yes      | Session identifier for this observation request                                                                                                                                                                                                          |
| `start_datetime` | RFC 3339 datetime | Yes      | Start of the requested time window (inclusive, GPS Time)                                                                                                                                                                                                 |
| `end_datetime`   | RFC 3339 datetime | Yes      | End of the requested time window (exclusive, GPS Time)                                                                                                                                                                                                   |
| `sampling_rate`  | integer           | No       | Sample rate in seconds (must be > 0)                                                                                                                                                                                                                     |
| `properties`     | array of strings  | No       | Observation properties to include. Defaults to all except `doppler`. Allowed values: `fcn`, `code`, `phase`, `snr`, `doppler`, `ssi`, `epoch_flag`, `epoch_frac_ps`, `clock_offset`, `loss_of_lock`, `half_cycle_ambiguity`, `boc_tracking`, `lock_time` |
| `constellations` | array of strings  | No       | Satellite systems to include: `G` (GPS), `R` (GLONASS), `E` (Galileo), `J` (QZSS), `C` (BeiDou), `I` (NavIC), `S` (SBAS)                                                                                                                                 |
| `satellites`     | array of integers | No       | Satellite PRN/slot numbers to include                                                                                                                                                                                                                    |
| `signals`        | array of strings  | No       | Observation codes to include (two characters, e.g., `1C`)                                                                                                                                                                                                |

## Response Formats

Negotiated via the `Accept` header:

| Media type                             | Description                        |
| -------------------------------------- | ---------------------------------- |
| `application/vnd.apache.arrow.stream`  | Apache Arrow IPC stream (default)  |
| `application/vnd.apache.parquet`       | Apache Parquet                     |
| `application/vnd.igs.rinex; version=4` | RINEX 4                            |
| `application/vnd.igs.rinex; version=3` | RINEX 3                            |
| `application/vnd.igs.rinex; version=2` | RINEX 2                            |
| `application/json`                     | JSON envelope (see OpenAPI schema) |

## Response Schema

Columnar responses conform to the [Raw Observations Schema](../../schemas/raw_observations/v1/observation-spec.md). Each row represents a single observation — one signal measurement for one satellite at one epoch.

## Errors

| Status | Description                                                                                                                  |
| ------ | ---------------------------------------------------------------------------------------------------------------------------- |
| `401`  | Missing or invalid Bearer token (see [Authentication](../auth.md))                                                           |
| `404`  | Station ID not found in the catalog                                                                                          |
| `413`  | Payload too large (see [Request Limits](../request-limits.md#advertising-limits))                                            |
| `422`  | Validation error (invalid or conflicting query parameters; see [Error Responses §422](../errors.md#validation-failures-422)) |

## Related

- [Availability endpoint](availability.md) — query coverage and integrity hashes without fetching observations
- [Routing](../routing.md) — URL structure and supplementary aspects
- [Authentication](../auth.md) — OAuth 2.0 Bearer tokens
- [Product Schemas](../../schemas/README.md) — registered aspects for this product
