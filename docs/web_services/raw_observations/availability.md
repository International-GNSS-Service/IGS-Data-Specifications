# Raw Observations Availability Endpoint

**Product:** `raw-observations` · **Aspect:** `availability` · **Path:** `GET /raw-observations/v1/availability`

## Overview

The availability aspect endpoint exposes a compact roll-up index of GNSS observation coverage. It allows clients to determine whether observation data exists for one or more stations and time ranges — and at what constellation, satellite, and signal granularity — without retrieving the observations themselves.

This is the primary endpoint used by sync clients to discover discrepancies before initiating a data transfer (see [Synchronization Protocol](../../sync-protocol.md)).

## Endpoint

```
GET /{service-root}/raw-observations/v1/availability
```

## Authentication

This endpoint requires a valid OAuth 2.0 Bearer token (see [Authentication](../auth.md)).

## Query Parameters

| Parameter        | Type              | Required | Description                                                                                                     |
| ---------------- | ----------------- | -------- | --------------------------------------------------------------------------------------------------------------- |
| `resolution`     | string            | Yes      | Temporal resolution of the returned bins: `5m`, `1h`, `1d`, or `1mo`                                            |
| `start_datetime` | RFC 3339 datetime | Yes      | Start of the query time window (inclusive, GPS Time)                                                            |
| `end_datetime`   | RFC 3339 datetime | Yes      | End of the query time window (exclusive, GPS Time)                                                              |
| `station_id`     | array of strings  | No       | Nine-character IGS station identifiers to include (e.g., `ALGO00CAN`). Omit to query across all stations.       |
| `properties`     | array of strings  | No       | Metric fields to return (see [Property selection](#property-selection)). When omitted, all fields are returned. |

### Property selection

`station_id` and `time_bin` are always returned.

**Root fields:** `epoch_count`, `expected_epoch_count`, `obs_count`, `slip_count`, `constellations`, `integrity_hash`

**Constellation fields:** Request a bare lowercase constellation identifier (e.g., `g`) to return all nested fields for that system, or use dot notation for individual fields (e.g., `g.obs_count`, `e.satellites`).

Supported constellation identifiers: `g` (GPS), `r` (GLONASS), `e` (Galileo), `c` (BeiDou), `j` (QZSS), `i` (NavIC), `s` (SBAS). See [Satellite Identifiers](../../conventions/satellite-identifiers.md).

Per-constellation fields: `{constellation}.obs_count`, `{constellation}.slip_count`, `{constellation}.satellites`, `{constellation}.signals`

Example: `?properties=epoch_count,g.obs_count,e.satellites,integrity_hash`

## Response Formats

Negotiated via the `Accept` header:

| Media type                            | Description                       |
| ------------------------------------- | --------------------------------- |
| `application/vnd.apache.arrow.stream` | Apache Arrow IPC stream (default) |
| `application/json`                    | JSON representation               |

## Response Schema

Responses conform to the [Availability Schema](../../schemas/raw_observations/v1/availability-spec.md). Each record covers a time bin at the requested `resolution` and includes the distinct constellations, satellites, and signals present and an aggregated xxHash64 fingerprint used for sync verification (see [Integrity Hash Specification](../../schemas/raw_observations/v1/integrity-hash.md)).

## Errors

| Status | Description                                                                                                                  |
| ------ | ---------------------------------------------------------------------------------------------------------------------------- |
| `401`  | Missing or invalid Bearer token (see [Authentication](../auth.md))                                                           |
| `413`  | Payload too large                                                                                                            |
| `422`  | Validation error (invalid or conflicting query parameters; see [Error Responses §422](../errors.md#validation-failures-422)) |

## Related

- [Observations endpoint](raw_observations.md) — retrieve the underlying observation data
- [Availability Schema](../../schemas/raw_observations/v1/availability-spec.md) — full field definitions
- [Integrity Hash Specification](../../schemas/raw_observations/v1/integrity-hash.md) — canonical hash algorithm embedded in availability records
- [Synchronization Protocol](../../sync-protocol.md) — how the integrity hash column drives federated reconciliation
