# GNSS Observations Availability Schema

**Version:** 0.1.0 (draft)

**Domain:** Storage & Data Access

## 1. Concept & Purpose

The **GNSS Availability Schema** is the foundational inventory layer of the IGS data lakehouse. Its sole purpose is to definitively answer the fundamental question: _"What data do we actually have?"_

Rather than forcing users to download legacy RINEX files to discover if a station tracked the Galileo E5a signal on a specific day, the Availability schema provides a highly queryable, columnar index of observation presence. It acts as the canonical source of truth for data center synchronization, web service inventory endpoints, and spatial-temporal data discovery.

## 2. Scope & Strict Boundaries

To maintain logical purity and a clear separation of concerns, this schema adheres to strict boundary conditions.

### What the Availability Schema IS:

- **Derived Strictly from Observation Rows:** The fields in this schema are computed using the rows of the [observation schema](./observation-spec.md) and basic time mathematics — never directly from source formats (e.g., RINEX observation files or RTCM streams). Ingestion normalizes those sources into observation rows (resolving signal codes, satellite identifiers, etc.) before computing availability (counts, hash).
- **A Count and Presence Index:** It records observation volumes (`obs_count`), expected temporal volumes (`expected_epoch_count`), and the sets of distinct constellations, satellites, and signals that were tracked.
- **An Inventory of Receiver-Reported Flags:** It counts receiver-reported health flags (e.g., `loss_of_lock`) as recorded in the observation schema, without re-deriving or validating them.

### What the Availability Schema IS NOT:

- **Not a Quality Assurance (QA) Product:** This schema contains no statistics evaluating the physical characteristics of the measurements (e.g., Signal-to-Noise Ratio, multipath combinations). Furthermore, algorithmically detected cycle slips (e.g. using geometry-free combinations) belong in QA; this schema only counts the `loss_of_lock` flag as recorded in the observation schema.
- **Minimal External Dependencies:** Generating this schema requires no external geodetic products (no orbits, no clock corrections, no elevation masks). The one external input required is the station's nominal sampling rate, used only to compute `expected_epoch_count`. While calculating an _expected observation count_ (which satellite signals should theoretically be visible) requires orbit data and elevation masks, and thus belongs in QA, the expected epoch count is a simple function of sample rate and window size.

## 3. The Roll-Up Architecture

The schema is designed around a **Pre-Materialized Base Grain** (typically 5-minute time bins).

Because the schema contains only intrinsic counts and sets (stored as arrays), it supports mathematically perfect, arbitrary time roll-ups using standard SQL aggregation functions. Researchers and web services can instantly compute hourly, daily, or monthly availability without ever reprocessing the raw data:

- **Time Roll-up:** `SUM(obs_count)` across all 5-minute bins in a day yields the exact daily observation count.
- **Presence Roll-up:** Flattening, deduplicating, and sorting array elements (e.g., `array_sort(array_distinct(flatten(array_agg(...))))`) across all bins in a day perfectly maps every distinct GNSS system, satellite, and signal tracked by the receiver that day.
- **Hash Roll-up:** `BIT_XOR(integrity_hash)` across all bins in a day produces the integrity fingerprint for the observations recorded that day.

### Time Bin Boundaries & Inclusivity

To prevent double-counting and ensure mathematically perfect roll-ups, all time bins in this schema operate on a **strictly half-open interval: `[start_time, end_time)`**.

- **Inclusive Start:** Observations occurring exactly on the `time_bin` timestamp are **included** in that bin.
- **Exclusive End:** Observations occurring exactly on the closing boundary are **excluded** from that bin and pushed to the subsequent bin.

#### Concrete Example (5-Minute Bin)

For a `time_bin` labeled `2024-01-01 12:00:00`:

- An observation at `12:00:00.000` belongs in this bin.
- An observation at `12:04:59.999` belongs in this bin.
- An observation at exactly `12:05:00.000` **does not** belong in this bin. It becomes the first observation of the subsequent `2024-01-01 12:05:00` bin.

This strict `[start, end)` rule guarantees that when rolling up 5-minute bins into hourly or daily aggregates, no single observation is ever dropped or counted twice, regardless of the sampling frequency (e.g., 1Hz, 10Hz, or 30s).

## 4. Schema Definition

To maximize performance in columnar storage formats (Apache Iceberg / Parquet) and streamable IPC formats (Apache Arrow), the schema organizes availability metrics into root-level summary fields and nested structs partitioned by GNSS constellation.

### 4.1 Root Fields (Partitioning & Top-Level Summary)

These columns serve as the primary routing indices and provide high-level summaries, allowing query engines to evaluate data completeness without opening the nested structs.

| Field                  | Type            | Description                                                                                                                                                                  |
| ---------------------- | --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `station_id`           | `string`        | The canonical 9-character IGS station identifier (e.g., `ALGO00CAN`).                                                                                                        |
| `time_bin`             | `timestamp(us)` | The start time of the aggregation window in GPS Time (e.g., `2024-01-01 12:05:00`).                                                                                          |
| `bin_duration`         | `int32`         | The duration of the aggregation window in seconds (e.g., `300` for 5-minute bins).                                                                                           |
| `epoch_count`          | `int32`         | The actual number of distinct observation epochs recorded within the time bin.                                                                                               |
| `expected_epoch_count` | `int32`         | The theoretical number of epochs expected in this time bin, based solely on the station's nominal sampling rate.                                                             |
| `obs_count`            | `int32`         | The number of [observation schema](./observation-spec.md) rows within the time bin, i.e. the rows hashed into `integrity_hash`. Equal to `SUM` of `{constellation}.obs_count`. |
| `slip_count`           | `int32`         | The number of [observation schema](./observation-spec.md) rows within the time bin where `loss_of_lock` is `true`. Equal to `SUM` of `{constellation}.slip_count` across all constellation structs.            |
| `constellations`       | `list<string>`  | An array containing distinct canonical constellation IDs present in this bin (e.g., `['E', 'G', 'R']`).                                                                   |
| `integrity_hash`       | `int64`         | The aggregated 64-bit XOR sum of all underlying observation hashes for this time bin. _(See the [Integrity Hash Algorithm Specification](./integrity-hash.md))._             |

### 4.2 Constellation Structs

For each supported GNSS constellation, the schema provides a dedicated nested struct containing the detailed inventory metrics for that system. Struct field names use the lowercase canonical `constellation` identifiers defined in [Satellite Identifiers](../../../conventions/satellite-identifiers.md) (e.g., `g`, `r`, `e`). A constellation with no observations in the bin has a `null` struct.

All `list` fields in this schema contain **distinct values sorted in ascending order** (numeric order for integers, byte order for strings), so that equal sets always compare as equal arrays across data centers.

| Field                        | Type           | Description                                                                                                                                                                                                                                 |
| ---------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `{constellation}.obs_count`  | `int32`        | The number of [observation schema](./observation-spec.md) rows for this constellation within the time bin, regardless of null measurements. Summed into the root-level `obs_count`. _Example: `g.obs_count`._                               |
| `{constellation}.slip_count` | `int32`        | The number of [observation schema](./observation-spec.md) rows for this constellation within the time bin where `loss_of_lock` is `true`. Summed into the root-level `slip_count`. _Example: `g.slip_count`._                           |
| `{constellation}.satellites` | `list<int>`    | An array of distinct logical `satellite`s present in the bin for this constellation. _Example: `[1, 14, 21]`._                                                                                                                              |
| `{constellation}.signals`    | `list<string>` | An array of distinct `signal` codes present in the bin for this constellation. _Example: `['1C', '2W', '5Q']`._                                                                                                                             |
