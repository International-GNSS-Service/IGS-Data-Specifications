# GNSS Observation Availability Schema

**Version:** 0.1.0 (draft)

**Domain:** Storage & Data Access

## 1. Concept & Purpose

The **GNSS Observation Availability Schema** answers the question _"What data do we have, and is it fit for my purpose?"_ for every station, time bin, constellation, satellite, and signal.

Rather than forcing users to download observations to discover whether a station tracked the Galileo E5a signal on a specific day or how continuously each satellite was tracked, the availability tables provide a small, queryable index over the [observation schema](./observation-spec.md). They are the source of truth for data center synchronization, web service discovery, and spatio-temporal data discovery.

Availability is a **lattice of flat tables**: one per combination of observation grain and bin duration. Each grain adds one observation dimension to the station and time bin, so a client reads only the detail it needs: a network-wide coverage map reads the coarsest table, and diagnosing one signal on one satellite reads the finest. New signals and constellations are new row values, not schema changes.

## 2. Scope

### What Availability IS:

- **Derived from stored observation rows alone.** Every column is computed from rows of the [observation schema](./observation-spec.md) as stored and distributed, never directly from source formats (e.g., RINEX observation files or RTCM streams), and never from a partial view of the rows seen by a single ingest. No column requires another input.
- **A single table per grain and bin duration.** Presence counts and tracking quality at the same grain live in the same row.
- **Deterministic.** Two data centers holding the same observation rows compute identical availability rows.
- **A count of receiver-reported flags.** It counts the `loss_of_lock` flag as recorded in the observation schema, without re-deriving or validating it.

### What Availability IS NOT:

- **Not a processing product.** It contains no algorithmically detected cycle slips, multipath combinations, positioning residuals, or comparisons against precise orbits or reference coordinates. These depend on algorithm choices that two data centers would not reproduce identically.
- **Not dependent on external inputs.** Columns that need station metadata (e.g., the nominal sampling interval), broadcast navigation (e.g., satellite elevation or the satellites in view), or satellite metadata (e.g., the signals each satellite transmits) are not included. Completeness against an expected count is therefore not part of this version.
- **Not a delivery log.** Properties of a single transmission (e.g., how a streamed epoch was assembled, which caster carried it) belong to the streaming interface and are not recorded here.
- **Not null-filled.** A bin, constellation, satellite, signal, or satellite signal with no observation rows has no row.

## 3. The Availability Lattice

### 3.1 Grains

The lattice has five grains. Each grain's key adds dimensions to the station and time bin:

| Grain                | Key dimensions (beyond station and time bin) | Table name prefix               |
| -------------------- | -------------------------------------------- | ------------------------------- |
| **Station**          | —                                            | `station_availability`          |
| **Constellation**    | `constellation`                              | `constellation_availability`    |
| **Satellite**        | `constellation`, `satellite`                 | `satellite_availability`        |
| **Signal**           | `constellation`, `signal`                    | `signal_availability`           |
| **Satellite signal** | `constellation`, `satellite`, `signal`       | `satellite_signal_availability` |

A **satellite signal** is one signal on one satellite. Satellite and signal are sibling dimensions under constellation: neither is a roll-up of the other, and both roll up to constellation.

### 3.2 Bin Durations

Three bin durations are defined:

| Bin duration | `bin_duration_s` | Table suffix | Purpose                                                                |
| ------------ | -------------- | ------------ | ---------------------------------------------------------------------- |
| 5 minutes    | `300`          | `_5m`        | Real-time operations: outages and signal dropouts.                     |
| 1 hour       | `3600`         | `_1h`        | Near-real-time monitoring and per-satellite tracking.                  |
| 1 day        | `86400`        | `_1d`        | Archive discovery and long time-series coverage (one GPS day per bin). |

Each combination of grain and bin duration is a separate table (e.g., `constellation_availability_1h`). Bin durations are never mixed within one table, so a plain `SUM` over a table never double-counts. Tables are qualified by the product namespace in catalogs (e.g., `observations.signal_availability_5m`).

### 3.3 Materialization

This specification defines fifteen tables, one per grain and bin duration. Every table is optional: each data center chooses which to materialize, based on its users and storage budget. One might hold only the `_1d` tables; another `_1h` and `_1d`; another `_5m` at the station grain alone. A table that is materialized MUST follow its definition in [§6](#6-table-definitions).

Durations a data center does not hold can be derived from shorter ones at the same grain with the roll-up rules of [§5](#5-roll-up-rules). Coarser windows (weeks, months, years) are never materialized; clients compute them the same way.

### 3.4 Volume

Estimated rows per station per GPS day, for a heavily multi-GNSS receiver (about 5 constellations and 190 satellite signals per epoch), to help data centers choose which tables to materialize. Distinct satellites and satellite signals grow with bin duration as satellites rise and set.

| Grain                | Rows per bin (5m / 1h / 1d) | `_5m` (288 bins) | `_1h` (24 bins) | `_1d` (1 bin) |
| -------------------- | --------------------------- | ---------------: | --------------: | ------------: |
| **Station**          | 1 / 1 / 1                   |              288 |              24 |             1 |
| **Constellation**    | ~5 / ~5 / ~5                |           ~1,400 |            ~120 |            ~5 |
| **Satellite**        | ~44 / ~55 / ~120            |          ~12,700 |          ~1,300 |          ~120 |
| **Signal**           | ~23 / ~25 / ~25             |           ~6,600 |            ~600 |           ~25 |
| **Satellite signal** | ~190 / ~240 / ~520          |          ~55,000 |          ~5,800 |          ~520 |
| **All grains**       |                             |      **~76,000** |      **~7,800** |      **~670** |

For comparison, a station produces about 550,000 observation rows per day at a 30-second sampling interval and about 16 million at 1 Hz. The five-minute satellite and satellite-signal tables dominate the total; every other table combined holds about 17,000 rows per station-day (~3% of the 30-second observations, ~0.1% at 1 Hz).

## 4. Common Conventions

### 4.1 Keys

Every table carries the key columns of its grain:

| Column          | Type            | Grains                                             | Description                                                                                                                                             |
| --------------- | --------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `station_id`    | `string`        | all                                                | The canonical 9-character IGS station identifier (e.g., `ALGO00CAN`).                                                                                         |
| `time_bin_gpst` | `timestamp(us)` | all                                                | The start of the time bin in GPS Time, stored as a naive `timestamp(us)` with no timezone adjustment (e.g., `2024-01-01 12:05:00`).                                        |
| `bin_duration_s` | `int32`         | all                                                | The duration of the time bin in seconds (`300`, `3600`, or `86400`). Constant within a table; retained so that rows are self-describing when exchanged. |
| `constellation` | `string`        | constellation, satellite, signal, satellite signal | Canonical constellation identifier.                                                                                                             |
| `satellite`     | `int32`         | satellite, satellite signal                        | Logical broadcast index within the constellation.                                                                                                          |
| `signal`        | `string`        | signal, satellite signal                           | Canonical signal identifier (band + attribute, e.g., `1C`).                                                                                                 |

> [!NOTE]
> - Key columns are always required.
> - `constellation`, `satellite`, and `signal` use the canonical values of the [observation schema](./observation-spec.md), [Satellite Identifiers](../../../conventions/satellite-identifiers.md), and [Signal Identifiers](../../../conventions/signal-identifiers.md).
> - Timestamp columns (`time_bin_gpst`, `first_epoch_gpst`, `last_epoch_gpst`) follow [Time Representation](../../../conventions/time-representation.md) and are stored as naive `timestamp(us)` values with no timezone adjustment.
> - Column names and unit suffixes follow [Field Naming](../../../conventions/field-naming.md).

### 4.2 Time Bins

Bins are aligned to the GPS day: every GPS day starts a bin at every duration, and all tables of the same duration share the same bin boundaries. A `_1d` bin is exactly one GPS day, matching daily RINEX files.

All bins are **half-open intervals: `[time_bin_gpst, time_bin_gpst + bin_duration_s)`**.

- **Inclusive start:** Observations occurring exactly on the `time_bin_gpst` timestamp are **included** in that bin.
- **Exclusive end:** Observations occurring exactly on the closing boundary are **excluded** from that bin and belong to the next one.

For a 5-minute `time_bin_gpst` of `2024-01-01 12:00:00`:

- An observation at `12:00:00.000` belongs in this bin.
- An observation at `12:04:59.999` belongs in this bin.
- An observation at exactly `12:05:00.000` **does not** belong in this bin. It is the first observation of the `2024-01-01 12:05:00` bin.

This rule guarantees that when bins roll up into longer windows, no observation is dropped or counted twice, regardless of the sampling rate.

### 4.3 Values

- **Counts** are `int64`.
- **Lists** hold distinct values sorted in ascending order (numeric order for integers, byte order for strings), so that equal sets always compare as equal lists across data centers.
- **Epochs** are distinct observation timestamps (`epoch_gpst`, `epoch_frac_ps`).
- **Missing values.** Null is the only representation of a missing value, as in the [observation schema](./observation-spec.md#46-missing-invalid-and-zero-values). Every column that is not required is nullable. An optional column is null when the implementation does not compute it. Zero is a value: a count of `0` means none were observed, never "not computed".

### 4.4 Shared Types

One struct type is used across grains. A struct is one column; its fields are not separately optional.

#### `stats`

Summary statistics of a measured quantity, stored in mergeable form. Following [Field Naming](../../../conventions/field-naming.md#nested-structs), inner fields are unitless and inherit their unit from the parent column name. Mean and standard deviation are derived on read: mean = `sum / count`, variance = `sum_sq / count − mean²`.

| Field    | Type      | Description                  |
| -------- | --------- | ---------------------------- |
| `count`  | `int64`   | Number of values summarized. |
| `sum`    | `float64` | Sum of the values.           |
| `sum_sq` | `float64` | Sum of the squared values.   |
| `min`    | `float64` | Smallest value.              |
| `max`    | `float64` | Largest value.               |

## 5. Roll-up Rules

Every column has one of four kinds, which determine how it combines across time bins and across dimensions:

| Kind               | Across time bins | Across dimensions | Examples                                          |
| ------------------ | ---------------- | ----------------- | ------------------------------------------------- |
| **Additive**       | `SUM`            | `SUM`             | row counts, presence counts                       |
| **Time-additive**  | `SUM`            | not derivable     | distinct epoch counts                             |
| **Mergeable**      | merge rule       | merge rule        | lists, hashes, first and last epochs, `cn0_dbhz`  |
| **Time-mergeable** | merge rule       | not derivable     | per-epoch statistics such as satellites per epoch |

Merge rules:

- **Lists:** distinct sorted union, `array_sort(array_distinct(flatten(array_agg(...))))`.
- **Hashes:** `BIT_XOR`.
- **First and last epochs:** `MIN` and `MAX`.
- **`stats`:** `SUM` of `count`, `sum`, and `sum_sq`; `MIN` of `min`; `MAX` of `max`.

Distinct epoch counts are time-additive because every epoch belongs to exactly one bin. They do not roll up across dimensions: a satellite's epochs are the union of its signals' epochs, not their sum. Per-epoch statistics (e.g., satellites tracked per epoch) are likewise computed for each grain from its own epochs.

**Materialization.** At each grain, the shortest bin duration a data center materializes is computed from observation rows. Longer bin durations at the same grain can be computed from it with the rules above, without reprocessing observations.

## 6. Table Definitions

Each grain lists its key and its non-key columns. Key columns are defined in [§4.1](#41-keys). Column definitions are identical at every bin duration of a grain.

### 6.1 Station Availability

Key: `(station_id, time_bin_gpst, bin_duration_s)`

|                          |             5m            |             1h            |             1d            |
| ------------------------ | :-----------------------: | :-----------------------: | :-----------------------: |
| **Table**                | `station_availability_5m` | `station_availability_1h` | `station_availability_1d` |
| **Rows per station-day** |            288            |             24            |             1             |

| Column                   | Type            | Required | Kind           | Description                                                                             |
| ------------------------ | --------------- | -------- | -------------- | --------------------------------------------------------------------------------------- |
| `epoch_count`            | `int64`         | **Yes**  | Time-additive  | Distinct observation epochs in the bin.                                                 |
| `observation_count`      | `int64`         | **Yes**  | Additive       | Observation rows in the bin.                                                            |
| `loss_of_lock_count`     | `int64`         | **Yes**  | Additive       | Rows where `loss_of_lock` is `true`.                                                    |
| `first_epoch_gpst`       | `timestamp(us)` | **Yes**  | Mergeable      | Earliest observation epoch in the bin (naive `timestamp(us)`).                          |
| `last_epoch_gpst`        | `timestamp(us)` | **Yes**  | Mergeable      | Latest observation epoch in the bin (naive `timestamp(us)`).                            |
| `tracked_constellations` | `list<string>`  | **Yes**  | Mergeable      | Distinct constellations present in the bin (e.g., `['E', 'G', 'R']`).                   |
| `integrity_hash`         | `int64`         | **Yes**  | Mergeable      | XOR of the [integrity hashes](./integrity-hash.md) of all observation rows in the bin.  |
| `satellites_per_epoch`   | `stats`         | No       | Time-mergeable | Distribution over epochs of the number of satellites with at least one observation row. |

### 6.2 Constellation Availability

Key: `(station_id, time_bin_gpst, bin_duration_s, constellation)`

|                          |                5m               |                1h               |                1d               |
| ------------------------ | :-----------------------------: | :-----------------------------: | :-----------------------------: |
| **Table**                | `constellation_availability_5m` | `constellation_availability_1h` | `constellation_availability_1d` |
| **Rows per station-day** |              ~1,400             |               ~120              |                ~5               |

| Column                  | Type            | Required | Kind           | Description                                                                                         |
| ----------------------- | --------------- | -------- | -------------- | --------------------------------------------------------------------------------------------------- |
| `epoch_count`           | `int64`         | **Yes**  | Time-additive  | Distinct epochs in the bin with at least one row for the constellation.                             |
| `observation_count`     | `int64`         | **Yes**  | Additive       | Observation rows for the constellation in the bin.                                                  |
| `loss_of_lock_count`    | `int64`         | **Yes**  | Additive       | Rows where `loss_of_lock` is `true`.                                                                |
| `first_epoch_gpst`      | `timestamp(us)` | **Yes**  | Mergeable      | Earliest epoch in the bin with a row for the constellation (naive `timestamp(us)`).                 |
| `last_epoch_gpst`       | `timestamp(us)` | **Yes**  | Mergeable      | Latest epoch in the bin with a row for the constellation (naive `timestamp(us)`).                   |
| `tracked_satellites`    | `list<int32>`   | **Yes**  | Mergeable      | Distinct satellites tracked in the bin (e.g., `[1, 14, 21]`).                                       |
| `tracked_signals`       | `list<string>`  | **Yes**  | Mergeable      | Distinct signals tracked in the bin (e.g., `['1C', '2W', '5Q']`).                                   |
| `integrity_hash`        | `int64`         | **Yes**  | Mergeable      | XOR of the integrity hashes of the constellation's observation rows.                                |
| `satellite_epoch_count` | `int64`         | No       | Additive       | Distinct (satellite, epoch) pairs with at least one row.                                            |
| `satellites_per_epoch`  | `stats`         | No       | Time-mergeable | Distribution over the constellation's epochs of the number of its satellites with at least one row. |

### 6.3 Satellite Availability

Key: `(station_id, time_bin_gpst, bin_duration_s, constellation, satellite)`

|                          |              5m             |              1h             |              1d             |
| ------------------------ | :-------------------------: | :-------------------------: | :-------------------------: |
| **Table**                | `satellite_availability_5m` | `satellite_availability_1h` | `satellite_availability_1d` |
| **Rows per station-day** |           ~12,700           |            ~1,300           |             ~120            |

| Column               | Type            | Required | Kind          | Description                                                         |
| -------------------- | --------------- | -------- | ------------- | ------------------------------------------------------------------- |
| `epoch_count`        | `int64`         | **Yes**  | Time-additive | Distinct epochs in the bin with at least one row for the satellite. |
| `observation_count`  | `int64`         | **Yes**  | Additive      | Observation rows for the satellite in the bin.                      |
| `loss_of_lock_count` | `int64`         | **Yes**  | Additive      | Rows where `loss_of_lock` is `true`.                                |
| `first_epoch_gpst`   | `timestamp(us)` | **Yes**  | Mergeable     | Earliest epoch in the bin with a row for the satellite (naive `timestamp(us)`).     |
| `last_epoch_gpst`    | `timestamp(us)` | **Yes**  | Mergeable     | Latest epoch in the bin with a row for the satellite (naive `timestamp(us)`).       |
| `tracked_signals`    | `list<string>`  | **Yes**  | Mergeable     | Distinct signals tracked for the satellite in the bin.              |
| `integrity_hash`     | `int64`         | **Yes**  | Mergeable     | XOR of the integrity hashes of the satellite's observation rows.    |

### 6.4 Signal Availability

Key: `(station_id, time_bin_gpst, bin_duration_s, constellation, signal)`

|                          |            5m            |            1h            |            1d            |
| ------------------------ | :----------------------: | :----------------------: | :----------------------: |
| **Table**                | `signal_availability_5m` | `signal_availability_1h` | `signal_availability_1d` |
| **Rows per station-day** |          ~6,600          |           ~600           |           ~25            |

| Column               | Type            | Required | Kind          | Description                                                      |
| -------------------- | --------------- | -------- | ------------- | ---------------------------------------------------------------- |
| `epoch_count`        | `int64`         | **Yes**  | Time-additive | Distinct epochs in the bin with at least one row for the signal. |
| `observation_count`  | `int64`         | **Yes**  | Additive      | Observation rows for the signal in the bin.                      |
| `pseudorange_count`  | `int64`         | **Yes**  | Additive      | Rows with non-null `pseudorange_m`.                              |
| `phase_count`        | `int64`         | **Yes**  | Additive      | Rows with non-null `phase_cyc`.                                  |
| `doppler_count`      | `int64`         | No       | Additive      | Rows with non-null `doppler_hz`.                                 |
| `cn0_count`          | `int64`         | No       | Additive      | Rows with non-null `cn0_dbhz`.                                   |
| `loss_of_lock_count` | `int64`         | **Yes**  | Additive      | Rows where `loss_of_lock` is `true`.                             |
| `first_epoch_gpst`   | `timestamp(us)` | **Yes**  | Mergeable     | Earliest epoch in the bin with a row for the signal (naive `timestamp(us)`).     |
| `last_epoch_gpst`    | `timestamp(us)` | **Yes**  | Mergeable     | Latest epoch in the bin with a row for the signal (naive `timestamp(us)`).       |
| `tracked_satellites` | `list<int32>`   | **Yes**  | Mergeable     | Distinct satellites that tracked the signal in the bin.          |
| `integrity_hash`     | `int64`         | **Yes**  | Mergeable     | XOR of the integrity hashes of the signal's observation rows.    |
| `cn0_dbhz`           | `stats`         | No       | Mergeable     | Statistics of the non-null `cn0_dbhz` values (dB-Hz).            |

Presence counts follow the observation schema's [null rules](./observation-spec.md#46-missing-invalid-and-zero-values): a zero `phase_cyc` is a value and is counted; a missing or invalid `pseudorange_m` or `phase_cyc` is null and is not.

### 6.5 Satellite Signal Availability

Key: `(station_id, time_bin_gpst, bin_duration_s, constellation, satellite, signal)`

|                          |                 5m                 |                 1h                 |                 1d                 |
| ------------------------ | :--------------------------------: | :--------------------------------: | :--------------------------------: |
| **Table**                | `satellite_signal_availability_5m` | `satellite_signal_availability_1h` | `satellite_signal_availability_1d` |
| **Rows per station-day** |              ~55,000               |               ~5,800               |                ~520                |

The finest grain. The observation row key is unique, so `observation_count` is also the satellite signal's distinct epoch count; no separate `epoch_count` is stored.

| Column               | Type            | Required | Kind      | Description                                                                  |
| -------------------- | --------------- | -------- | --------- | ---------------------------------------------------------------------------- |
| `observation_count`  | `int64`         | **Yes**  | Additive  | Observation rows for the satellite signal in the bin, one per epoch tracked. |
| `pseudorange_count`  | `int64`         | **Yes**  | Additive  | Observation rows with non-null `pseudorange_m`.                              |
| `phase_count`        | `int64`         | **Yes**  | Additive  | Rows with non-null `phase_cyc`.                                              |
| `doppler_count`      | `int64`         | No       | Additive  | Rows with non-null `doppler_hz`.                                             |
| `cn0_count`          | `int64`         | No       | Additive  | Rows with non-null `cn0_dbhz`.                                               |
| `loss_of_lock_count` | `int64`         | **Yes**  | Additive  | Rows where `loss_of_lock` is `true`.                                         |
| `first_epoch_gpst`   | `timestamp(us)` | **Yes**  | Mergeable | Earliest epoch in the bin with a row for the satellite signal (naive `timestamp(us)`). |
| `last_epoch_gpst`    | `timestamp(us)` | **Yes**  | Mergeable | Latest epoch in the bin with a row for the satellite signal (naive `timestamp(us)`).   |
| `integrity_hash`     | `int64`         | **Yes**  | Mergeable | XOR of the integrity hashes of the satellite signal's observation rows.      |
| `cn0_dbhz`           | `stats`         | No       | Mergeable | Statistics of the non-null `cn0_dbhz` values (dB-Hz).                        |

## 7. Computation

Availability tables are a function of the stored observation table, equivalent to a materialized view of it. They MUST reflect the observation rows as stored, after every deduplication, merge, late arrival, and deletion has been applied. An implementation that accumulates availability during ingest MUST guarantee the same result as computing it from the stored rows.

The following approach is recommended (non-normative):

- **Recompute affected bins.** Determine the affected (station, bin) pairs from the source tables' change metadata: the partition values and file-level `station_id` and `epoch_gpst` bounds of data and delete files added since the last processed snapshot. Recompute each affected bin completely from the stored rows rather than applying deltas. Complete recomputation is idempotent and safe to retry.
- **Remove emptied bins.** A bin whose observation rows have all been deleted MUST have its availability rows removed at every grain.
- **Record the source state.** Each commit to an availability table records the source table snapshots it reflects (e.g., as snapshot properties). A restarted computation resumes from them, and consumers can determine which source state the availability tables describe.
- **Expose freshness.** Availability lags ingest by the computation cadence. Implementations should expose the most recent complete bin per table (a watermark) through the discovery interface, so that clients can distinguish data that is absent from data that is not yet reflected.

## 8. Consistency Invariants

For every `(station_id, time_bin_gpst, bin_duration_s)`, among tables of the same bin duration, where the columns compared are non-null on both sides:

- **Additive columns** of every coarser grain MUST equal the `SUM` over the matching rows of any finer grain that is materialized at the same bin duration.
- **Lists** MUST equal the distinct sorted values in the matching finer rows (e.g., `satellite_availability.tracked_signals` is the distinct `signal` values of the satellite's rows).
- **Hashes** MUST equal the `BIT_XOR` of the matching finer hashes, so `station_availability.integrity_hash` is the same XOR at every grain.
- **First and last epochs** MUST equal the `MIN` and `MAX` of the matching finer rows.
- **Epoch counts** MUST satisfy, for each row: the largest `epoch_count` (or, for satellite signals, `observation_count`) among the finer rows it contains ≤ its `epoch_count` ≤ `station_availability.epoch_count`.

For every grain, each `_1h` and `_1d` row MUST equal the roll-up ([§5](#5-roll-up-rules)) of the shorter-duration rows of the same grain that it contains, where they are materialized.

The floating-point fields of `stats` columns are exempt from exact equality: a roll-up and a direct computation of the same bin may sum in different orders, so they need only agree to within floating-point rounding. Every other field, including the integer `count` of a `stats` column, MUST be exactly equal.

## 9. Synchronization

The [Synchronization Protocol](../../../sync-protocol.md) compares availability across data centers. Only **required columns** are used. Optional columns are not: data centers may compute different subsets of them, and the floating-point fields of `stats` columns depend on summation order.

Verifiers MUST compare `observation_count` alongside `integrity_hash`: XOR cancels a pair of identical rows, so a duplicated row leaves the hash unchanged but changes the count. Because every grain carries both, a mismatched bin can be narrowed to a constellation, a satellite or signal, and finally a satellite signal before any observations are transferred.

Data centers that materialize different tables compare at a bin duration and grain both can produce: a data center holding shorter bins rolls them up ([§5](#5-roll-up-rules)) to match its peer. Narrowing stops at the finest grain and shortest bin duration the two have in common.

## 10. Open Questions

- **Sampling-rate dimension.** The key cannot distinguish a station's 30 s and 1 Hz data streams. A stream or sampling-rate key column depends on the stream provenance revision of the observation schema, and must be settled before this key is relied on for synchronization.
