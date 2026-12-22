# Observations Availability Endpoints

**Product:** `observations`

**Aspects:**
- `station-availability`
- `constellation-availability`
- `satellite-availability`
- `signal-availability`
- `satellite-signal-availability`

## Overview

The availability endpoints expose a roll-up index of GNSS observation coverage. They let clients determine whether observation data exists for one or more stations and time ranges, at what constellation, satellite, signal, and satellite-signal detail, and how fit it is for their purpose, without retrieving the observations themselves.

These are the endpoints sync clients use to find discrepancies before transferring any data (see [Synchronization Protocol](../../sync-protocol.md)).

## Endpoints

Each endpoint serves one grain of the [Availability Schema](../../schemas/observations/v1/availability-spec.md#31-grains), at the bin duration selected by `resolution`:

| Endpoint                                                            | Grain            | Tables                                     |
| ------------------------------------------------------------------- | ---------------- | ------------------------------------------ |
| `GET /{service-root}/observations/v1/station-availability`          | Station          | `station_availability_{5m,1h,1d}`          |
| `GET /{service-root}/observations/v1/constellation-availability`    | Constellation    | `constellation_availability_{5m,1h,1d}`    |
| `GET /{service-root}/observations/v1/satellite-availability`        | Satellite        | `satellite_availability_{5m,1h,1d}`        |
| `GET /{service-root}/observations/v1/signal-availability`           | Signal           | `signal_availability_{5m,1h,1d}`           |
| `GET /{service-root}/observations/v1/satellite-signal-availability` | Satellite signal | `satellite_signal_availability_{5m,1h,1d}` |

Each endpoint is a separate supplementary aspect: a data center advertises each one it implements through the [conformance endpoint](../conformance.md), and returns `501 Not Implemented` for the others.

## Authentication

These endpoints require a valid OAuth 2.0 Bearer token (see [Authentication](../auth.md)).

## Query Parameters

| Parameter        | Type              | Required | Description                                                                                                                        |
| ---------------- | ----------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `resolution`     | string            | Yes      | Bin duration of the returned rows: `5m`, `1h`, or `1d` (see [Resolution](#resolution)).                                            |
| `start_datetime` | RFC 3339 datetime | Yes      | Start of the query time window (inclusive, GPS Time).                                                                              |
| `end_datetime`   | RFC 3339 datetime | Yes      | End of the query time window (exclusive, GPS Time).                                                                                |
| `station_id`     | array of strings  | No       | Nine-character IGS station identifiers to include (e.g., `ALGO00CAN`). Omit to query across all stations.                          |
| `properties`     | array of strings  | No       | Columns of the endpoint's grain to return (see [Property selection](#property-selection)). When omitted, all columns are returned. |
| `constellations` | array of strings  | No       | Canonical constellation identifiers to include (e.g., `G`, `E`; see [Satellite Identifiers](../../conventions/satellite-identifiers.md)). Not accepted by `station-availability`. |
| `satellites`     | array of integers | No       | Logical satellite indices to include (see [Satellite Identifiers](../../conventions/satellite-identifiers.md)). Accepted only by `satellite-availability` and `satellite-signal-availability`. |
| `signals`        | array of strings  | No       | Canonical signal identifiers to include (e.g., `1C`; see [Signal Identifiers](../../conventions/signal-identifiers.md)). Accepted only by `signal-availability` and `satellite-signal-availability`. |

A filter on a dimension the grain does not have is a validation error (`422`).

### Resolution

`resolution` selects the bin duration: `5m`, `1h`, and `1d` return rows of the `_5m`, `_1h`, and `_1d` tables of the endpoint's grain. `start_datetime` and `end_datetime` SHOULD fall on bin boundaries of the requested resolution ([§4.2](../../schemas/observations/v1/availability-spec.md#42-time-bins)); rows are returned for every bin that starts within the window.

A server answers a resolution either from the materialized table of that duration or by rolling up a shorter materialized table of the same grain with the schema's [roll-up rules](../../schemas/observations/v1/availability-spec.md#5-roll-up-rules). Both MUST return the same rows. A resolution the server can produce neither way is a validation error (`422`).

Longer windows (weeks, months, years) are not served. Clients compute them from `1d` rows with the same roll-up rules.

### Property selection

Key columns (`station_id`, `time_bin_gpst`, `bin_duration_s`, and the dimensions of the endpoint's grain) are always returned. `properties` selects among the other columns of the grain, as listed in the [Availability Schema](../../schemas/observations/v1/availability-spec.md#6-table-definitions). Naming a column of another grain is a validation error (`422`).

Optional columns the server does not compute are returned as null ([§4.3](../../schemas/observations/v1/availability-spec.md#43-values)), whether or not they are named in `properties`.

Example: `GET /observations/v1/satellite-availability?resolution=1h&properties=epoch_count,observation_count,integrity_hash`

## Advertising Capabilities

Data centers materialize different tables ([§3.3](../../schemas/observations/v1/availability-spec.md#33-materialization)). Servers SHOULD advertise, for each availability aspect in the [conformance](../conformance.md) response, the resolutions it serves, so that clients and sync peers can choose a common grain and bin duration without probing.

## Response Formats

Negotiated via the `Accept` header:

| Media type                            | Description                       |
| ------------------------------------- | --------------------------------- |
| `application/vnd.apache.arrow.stream` | Apache Arrow IPC stream (default) |
| `application/json`                    | JSON representation               |

## Response Schema

Responses conform to the endpoint's grain in the [Availability Schema](../../schemas/observations/v1/availability-spec.md). Each record covers one time bin at the requested `resolution` for one value of the grain's key, and includes an aggregated xxHash64 fingerprint used for sync verification (see [Integrity Hash Specification](../../schemas/observations/v1/integrity-hash.md)).

## Request Limits

The finer grains are large: a heavily multi-GNSS receiver produces roughly 55,000 `satellite_signal_availability_5m` rows per station-day ([§3.4](../../schemas/observations/v1/availability-spec.md#34-volume)). Servers SHOULD advertise per-endpoint limits (e.g., `max_stations`, a maximum window) through [Request Limits](../request-limits.md#advertising-limits), and MAY require `station_id` on `satellite-signal-availability`.

## Errors

| Status | Description                                                                                                                  |
| ------ | ---------------------------------------------------------------------------------------------------------------------------- |
| `401`  | Missing or invalid Bearer token (see [Authentication](../auth.md))                                                           |
| `413`  | Payload too large (see [Request Limits](../request-limits.md#advertising-limits))                                            |
| `422`  | Validation error (invalid or conflicting query parameters; see [Error Responses §422](../errors.md#validation-failures-422)) |
| `501`  | The data center does not implement this aspect (see [Conformance](../conformance.md))                                        |

## Related

- [Observations endpoint](observations.md) — retrieve the underlying observation data
- [Availability Schema](../../schemas/observations/v1/availability-spec.md) — full column definitions
- [Integrity Hash Specification](../../schemas/observations/v1/integrity-hash.md) — canonical hash algorithm embedded in availability records
- [Synchronization Protocol](../../sync-protocol.md) — how the integrity hash drives federated reconciliation
