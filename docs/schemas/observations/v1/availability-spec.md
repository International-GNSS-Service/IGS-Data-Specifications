# GNSS Observation Availability Schema

**Version:** 0.1.0 (draft)

**Domain:** Storage & Data Access

## 1. Concept & Purpose

The **GNSS Observation Availability Schema** answers the question _"What data do we have, and is it fit for my purpose?"_ for every station, time bin, constellation, satellite, and signal.

Rather than forcing users to download observations to discover whether a station tracked the Galileo E5a signal on a specific day or whether the tracking was complete for the satellites in view, the availability tables provide a small, queryable index over the [observation schema](./observation-spec.md). They are the source of truth for data center synchronization, web service discovery, and spatio-temporal data discovery.

Availability is a **lattice of flat tables**: one per combination of observation grain and bin duration. Each grain adds one observation dimension to the station and time bin, so a client reads only the detail it needs: a network-wide coverage map reads the coarsest table, and diagnosing one signal on one satellite reads the finest. New signals and constellations are new row values, not schema changes.

## 2. Scope

### What Availability IS:

- **Derived from stored observation rows.** Every column is computed from rows of the [observation schema](./observation-spec.md) as stored and distributed, never directly from source formats (e.g., RINEX observation files or RTCM streams), and never from a partial view of the rows seen by a single ingest. Some columns additionally require a declared external input ([§5](#5-field-categories)).
- **A single table per grain and bin duration.** Presence counts and tracking quality at the same grain live in the same row. Field categories ([§5](#5-field-categories)) record which inputs each column needs; they are documentation, not separate tables.
- **Deterministic.** Two data centers holding the same observation rows and the same declared inputs compute identical availability rows.
- **A count of receiver-reported flags.** It counts the `loss_of_lock` flag as recorded in the observation schema, without re-deriving or validating it.

### What Availability IS NOT:

- **Not a processing product.** It contains no algorithmically detected cycle slips, multipath combinations, positioning residuals, or comparisons against precise orbits or reference coordinates. These depend on algorithm choices that two data centers would not reproduce identically.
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

| Bin duration | `bin_duration` | Table suffix | Purpose                                                                |
| ------------ | -------------- | ------------ | ---------------------------------------------------------------------- |
| 5 minutes    | `300`          | `_5m`        | Real-time operations: outages and signal dropouts.                     |
| 1 hour       | `3600`         | `_1h`        | Near-real-time monitoring and per-satellite tracking.                  |
| 1 day        | `86400`        | `_1d`        | Archive discovery and long time-series coverage (one GPS day per bin). |

Each combination of grain and bin duration is a separate table (e.g., `constellation_availability_1h`). Bin durations are never mixed within one table, so a plain `SUM` over a table never double-counts. Tables are qualified by the product namespace in catalogs (e.g., `observations.signal_availability_5m`).

### 3.3 Materialization

This specification defines fifteen tables, one per grain and bin duration. Every table is optional: each data center chooses which to materialize, based on its users and storage budget. One might hold only the `_1d` tables; another `_1h` and `_1d`; another `_5m` at the station grain alone. A table that is materialized MUST follow its definition in [§7](#7-table-definitions).

Durations a data center does not hold can be derived from shorter ones at the same grain with the roll-up rules of [§6](#6-roll-up-rules). Coarser windows (weeks, months, years) are never materialized; clients compute them the same way.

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
| `station_id`    | `string`        | all                                                | The canonical 9-character IGS station identifier (e.g., `ALGO00CAN`).                                                                                   |
| `time_bin`      | `timestamp(us)` | all                                                | The start of the time bin in GPS Time (e.g., `2024-01-01 12:05:00`).                                                                                    |
| `bin_duration`  | `int32`         | all                                                | The duration of the time bin in seconds (`300`, `3600`, or `86400`). Constant within a table; retained so that rows are self-describing when exchanged. |
| `constellation` | `string`        | constellation, satellite, signal, satellite signal | Canonical constellation identifier.                                                                                                                     |
| `satellite`     | `int32`         | satellite, satellite signal                        | Logical broadcast index within the constellation.                                                                                                       |
| `signal`        | `string`        | signal, satellite signal                           | 2-character signal code (band + attribute, e.g., `1C`).                                                                                                 |

`constellation`, `satellite`, and `signal` use the canonical values of the [observation schema](./observation-spec.md) and [Satellite Identifiers](../../../conventions/satellite-identifiers.md). Key columns are always required.

### 4.2 Time Bins

Bins are aligned to the GPS day: every GPS day starts a bin at every duration, and all tables of the same duration share the same bin boundaries. A `_1d` bin is exactly one GPS day, matching daily RINEX files.

All bins are **half-open intervals: `[time_bin, time_bin + bin_duration)`**.

- **Inclusive start:** Observations occurring exactly on the `time_bin` timestamp are **included** in that bin.
- **Exclusive end:** Observations occurring exactly on the closing boundary are **excluded** from that bin and belong to the next one.

For a 5-minute `time_bin` of `2024-01-01 12:00:00`:

- An observation at `12:00:00.000` belongs in this bin.
- An observation at `12:04:59.999` belongs in this bin.
- An observation at exactly `12:05:00.000` **does not** belong in this bin. It is the first observation of the `2024-01-01 12:05:00` bin.

This rule guarantees that when bins roll up into longer windows, no observation is dropped or counted twice, regardless of the sampling rate.

### 4.3 Values

- **Counts** are `int64`.
- **Lists** hold distinct values sorted in ascending order (numeric order for integers, byte order for strings), so that equal sets always compare as equal lists across data centers.
- **Epochs** are distinct observation timestamps (`epoch`, `epoch_frac_ps`).
- **Elevation cutoff.** Every column that depends on satellite elevation uses a fixed cutoff of **10°**, so that values are comparable across stations. Station-specific horizon masks are not applied.
- **Nominal epochs** are the instants within a bin that are multiples of `nominal_interval_s` since the start of the GPS day.
- **Missing values.** Null is the only representation of a missing value, as in the [observation schema](./observation-spec.md#46-missing-invalid-and-zero-values). Every column that is not required is nullable. An optional column is null when the implementation does not compute it, or when an input it requires is unavailable for the bin. Zero is a value: a count of `0` means none were observed, never "not computed".

### 4.4 Shared Types

One struct type is used across grains. A struct is one column; its fields are not separately optional.

#### `stats`

Summary statistics of a measured quantity, stored in mergeable form. Mean and standard deviation are derived on read: mean = `sum / count`, variance = `sum_sq / count − mean²`.

| Field    | Type      | Description                  |
| -------- | --------- | ---------------------------- |
| `count`  | `int64`   | Number of values summarized. |
| `sum`    | `float64` | Sum of the values.           |
| `sum_sq` | `float64` | Sum of the squared values.   |
| `min`    | `float64` | Smallest value.              |
| `max`    | `float64` | Largest value.               |

## 5. Field Categories

Every column belongs to exactly one category, determined by the inputs it requires beyond the observation rows. The category records when a column can be computed, what invalidates it, and whether it participates in synchronization.

| Category                 | Inputs beyond observation rows                                                                                           | Invalidated by                                                         |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| **Intrinsic**            | None.                                                                                                                    | Changes to the observation rows in the bin.                            |
| **Station-dependent**    | Station metadata: the nominal sampling interval.                                                                         | The above, or a change to the station's metadata for the bin.          |
| **Navigation-dependent** | Broadcast navigation (orbits and satellite health), the station's reference position, and the nominal sampling interval. | The above, or a change to the navigation records valid during the bin. |
| **Satellite-dependent**  | All navigation-dependent inputs, and satellite metadata: the signals each satellite transmits.                           | The above, or a change to the satellite metadata.                      |

Each category includes the inputs of the categories above it. The table definitions in [§7](#7-table-definitions) give every column's category.

Rules:

- **Required columns are intrinsic.** Every implementation holding the observation rows can compute them. Columns that need external inputs are always optional.
- **Broadcast navigation is sufficient.** Navigation-dependent columns depend only on satellite geometry and health. At a station-to-satellite range of about 20,000 km, broadcast orbit errors of a few meters change elevation and azimuth by less than a microradian, so precise orbits do not change the result. Broadcast navigation also carries satellite health, which precise orbit products do not.
- **Navigation changes fan out.** Broadcast navigation is shared by all stations. A late or corrected navigation record invalidates the navigation-dependent columns of **every station's** bins within its validity window.

> [!NOTE]
> _The category of a column describes its inputs, not its subject. Signal-strength statistics, for example, describe tracking quality but are intrinsic, because they are computed from the `snr` column alone. Elevation-dependent quantities are navigation-dependent even when they summarize presence._

## 6. Roll-up Rules

Every column has one of five kinds, which determine how it combines across time bins and across dimensions:

| Kind               | Across time bins                     | Across dimensions | Examples                                          |
| ------------------ | ------------------------------------ | ----------------- | ------------------------------------------------- |
| **Additive**       | `SUM`                                | `SUM`             | row counts, presence counts                       |
| **Time-additive**  | `SUM`                                | not derivable     | distinct epoch counts, expected counts            |
| **Mergeable**      | merge rule                           | merge rule        | lists, hashes, first and last epochs, `snr`       |
| **Time-mergeable** | merge rule                           | not derivable     | per-epoch statistics such as satellites per epoch |
| **Bin attribute**  | value at the start of the merged bin | not applicable    | the nominal sampling interval                     |

Merge rules:

- **Lists:** distinct sorted union, `array_sort(array_distinct(flatten(array_agg(...))))`.
- **Hashes:** `BIT_XOR`.
- **First and last epochs:** `MIN` and `MAX`.
- **`stats`:** `SUM` of `count`, `sum`, and `sum_sq`; `MIN` of `min`; `MAX` of `max`.

Distinct epoch counts are time-additive because every epoch belongs to exactly one bin. They do not roll up across dimensions: a satellite's epochs are the union of its signals' epochs, not their sum. Per-epoch statistics (e.g., satellites tracked per epoch) are likewise computed for each grain from its own epochs.

**Materialization.** At each grain, the shortest bin duration a data center materializes is computed from observation rows. Longer bin durations at the same grain can be computed from it with the rules above, without reprocessing observations.

## 7. Table Definitions

Each grain lists its key and its non-key columns. Key columns are defined in [§4.1](#41-keys). Column definitions are identical at every bin duration of a grain.

### 7.1 Station

Key: `(station_id, time_bin, bin_duration)`

|                          |             5m            |             1h            |             1d            |
| ------------------------ | :-----------------------: | :-----------------------: | :-----------------------: |
| **Table**                | `station_availability_5m` | `station_availability_1h` | `station_availability_1d` |
| **Rows per station-day** |            288            |             24            |             1             |

| Column                   | Type            | Required | Category          | Kind           | Description                                                                                                       |
| ------------------------ | --------------- | -------- | ----------------- | -------------- | ----------------------------------------------------------------------------------------------------------------- |
| `epoch_count`            | `int64`         | **Yes**  | Intrinsic         | Time-additive  | Distinct observation epochs in the bin.                                                                           |
| `observation_count`      | `int64`         | **Yes**  | Intrinsic         | Additive       | Observation rows in the bin.                                                                                      |
| `loss_of_lock_count`     | `int64`         | **Yes**  | Intrinsic         | Additive       | Rows where `loss_of_lock` is `true`.                                                                              |
| `first_epoch`            | `timestamp(us)` | **Yes**  | Intrinsic         | Mergeable      | Earliest observation epoch in the bin.                                                                            |
| `last_epoch`             | `timestamp(us)` | **Yes**  | Intrinsic         | Mergeable      | Latest observation epoch in the bin.                                                                              |
| `tracked_constellations` | `list<string>`  | **Yes**  | Intrinsic         | Mergeable      | Distinct constellations present in the bin (e.g., `['E', 'G', 'R']`).                                             |
| `integrity_hash`         | `int64`         | **Yes**  | Intrinsic         | Mergeable      | XOR of the [integrity hashes](./integrity-hash.md) of all observation rows in the bin.                            |
| `satellites_per_epoch`   | `stats`         | No       | Intrinsic         | Time-mergeable | Distribution over epochs of the number of satellites with at least one observation row.                           |
| `nominal_interval_s`     | `float64`       | No       | Station-dependent | Bin attribute  | The station's nominal sampling interval in seconds, from station metadata, in effect at `time_bin`.               |
| `expected_epoch_count`   | `int64`         | No       | Station-dependent | Time-additive  | Nominal epochs in the bin. If the interval changes within the bin, nominal epochs under each interval are summed. |

### 7.2 Constellation

Key: `(station_id, time_bin, bin_duration, constellation)`

|                          |                5m               |                1h               |                1d               |
| ------------------------ | :-----------------------------: | :-----------------------------: | :-----------------------------: |
| **Table**                | `constellation_availability_5m` | `constellation_availability_1h` | `constellation_availability_1d` |
| **Rows per station-day** |              ~1,400             |               ~120              |                ~5               |

| Column                           | Type            | Required | Category             | Kind           | Description                                                                                                                                                       |
| -------------------------------- | --------------- | -------- | -------------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `epoch_count`                    | `int64`         | **Yes**  | Intrinsic            | Time-additive  | Distinct epochs in the bin with at least one row for the constellation.                                                                                           |
| `observation_count`              | `int64`         | **Yes**  | Intrinsic            | Additive       | Observation rows for the constellation in the bin.                                                                                                                |
| `loss_of_lock_count`             | `int64`         | **Yes**  | Intrinsic            | Additive       | Rows where `loss_of_lock` is `true`.                                                                                                                              |
| `first_epoch`                    | `timestamp(us)` | **Yes**  | Intrinsic            | Mergeable      | Earliest epoch in the bin with a row for the constellation.                                                                                                       |
| `last_epoch`                     | `timestamp(us)` | **Yes**  | Intrinsic            | Mergeable      | Latest epoch in the bin with a row for the constellation.                                                                                                         |
| `tracked_satellites`             | `list<int32>`   | **Yes**  | Intrinsic            | Mergeable      | Distinct satellites tracked in the bin (e.g., `[1, 14, 21]`).                                                                                                     |
| `tracked_signals`                | `list<string>`  | **Yes**  | Intrinsic            | Mergeable      | Distinct signals tracked in the bin (e.g., `['1C', '2W', '5Q']`).                                                                                                 |
| `integrity_hash`                 | `int64`         | **Yes**  | Intrinsic            | Mergeable      | XOR of the integrity hashes of the constellation's observation rows.                                                                                              |
| `satellite_epoch_count`          | `int64`         | No       | Intrinsic            | Additive       | Distinct (satellite, epoch) pairs with at least one row.                                                                                                          |
| `satellites_per_epoch`           | `stats`         | No       | Intrinsic            | Time-mergeable | Distribution over the constellation's epochs of the number of its satellites with at least one row.                                                               |
| `expected_satellite_epoch_count` | `int64`         | No       | Navigation-dependent | Time-additive  | Over the bin's nominal epochs, the number of (satellite, epoch) pairs where a healthy satellite of the constellation is above the cutoff, whether tracked or not. |

`satellite_epoch_count ÷ expected_satellite_epoch_count` is the constellation's tracking completeness. Because the expected count includes satellites that were never tracked, this grain, not the satellite grain, measures completeness against the satellites in view.

### 7.3 Satellite

Key: `(station_id, time_bin, bin_duration, constellation, satellite)`

|                          |              5m             |              1h             |              1d             |
| ------------------------ | :-------------------------: | :-------------------------: | :-------------------------: |
| **Table**                | `satellite_availability_5m` | `satellite_availability_1h` | `satellite_availability_1d` |
| **Rows per station-day** |           ~12,700           |            ~1,300           |             ~120            |

| Column                 | Type            | Required | Category             | Kind           | Description                                                                                                           |
| ---------------------- | --------------- | -------- | -------------------- | -------------- | --------------------------------------------------------------------------------------------------------------------- |
| `epoch_count`          | `int64`         | **Yes**  | Intrinsic            | Time-additive  | Distinct epochs in the bin with at least one row for the satellite.                                                   |
| `observation_count`    | `int64`         | **Yes**  | Intrinsic            | Additive       | Observation rows for the satellite in the bin.                                                                        |
| `loss_of_lock_count`   | `int64`         | **Yes**  | Intrinsic            | Additive       | Rows where `loss_of_lock` is `true`.                                                                                  |
| `first_epoch`          | `timestamp(us)` | **Yes**  | Intrinsic            | Mergeable      | Earliest epoch in the bin with a row for the satellite.                                                               |
| `last_epoch`           | `timestamp(us)` | **Yes**  | Intrinsic            | Mergeable      | Latest epoch in the bin with a row for the satellite.                                                                 |
| `tracked_signals`      | `list<string>`  | **Yes**  | Intrinsic            | Mergeable      | Distinct signals tracked for the satellite in the bin.                                                                |
| `integrity_hash`       | `int64`         | **Yes**  | Intrinsic            | Mergeable      | XOR of the integrity hashes of the satellite's observation rows.                                                      |
| `expected_epoch_count` | `int64`         | No       | Navigation-dependent | Time-additive  | Nominal epochs in the bin at which the satellite is healthy and above the cutoff.                                     |
| `elevation`            | `stats`         | No       | Navigation-dependent | Time-mergeable | Statistics of the satellite's elevation (degrees) at the epochs with a row for it, including epochs below the cutoff. |

### 7.4 Signal

Key: `(station_id, time_bin, bin_duration, constellation, signal)`

|                          |            5m            |            1h            |            1d            |
| ------------------------ | :----------------------: | :----------------------: | :----------------------: |
| **Table**                | `signal_availability_5m` | `signal_availability_1h` | `signal_availability_1d` |
| **Rows per station-day** |          ~6,600          |           ~600           |           ~25            |

| Column                       | Type            | Required | Category            | Kind          | Description                                                                                                                                                          |
| ---------------------------- | --------------- | -------- | ------------------- | ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `epoch_count`                | `int64`         | **Yes**  | Intrinsic           | Time-additive | Distinct epochs in the bin with at least one row for the signal.                                                                                                     |
| `observation_count`          | `int64`         | **Yes**  | Intrinsic           | Additive      | Observation rows for the signal in the bin.                                                                                                                          |
| `code_count`                 | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows with non-null `code`.                                                                                                                                           |
| `phase_count`                | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows with non-null `phase`.                                                                                                                                          |
| `loss_of_lock_count`         | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows where `loss_of_lock` is `true`.                                                                                                                                 |
| `first_epoch`                | `timestamp(us)` | **Yes**  | Intrinsic           | Mergeable     | Earliest epoch in the bin with a row for the signal.                                                                                                                 |
| `last_epoch`                 | `timestamp(us)` | **Yes**  | Intrinsic           | Mergeable     | Latest epoch in the bin with a row for the signal.                                                                                                                   |
| `tracked_satellites`         | `list<int32>`   | **Yes**  | Intrinsic           | Mergeable     | Distinct satellites that tracked the signal in the bin.                                                                                                              |
| `integrity_hash`             | `int64`         | **Yes**  | Intrinsic           | Mergeable     | XOR of the integrity hashes of the signal's observation rows.                                                                                                        |
| `doppler_count`              | `int64`         | No       | Intrinsic           | Additive      | Rows with non-null `doppler`.                                                                                                                                        |
| `snr_count`                  | `int64`         | No       | Intrinsic           | Additive      | Rows with non-null `snr`.                                                                                                                                            |
| `snr`                        | `stats`         | No       | Intrinsic           | Mergeable     | Statistics of the non-null `snr` values (dB-Hz).                                                                                                                     |
| `expected_observation_count` | `int64`         | No       | Satellite-dependent | Time-additive | Over the bin's nominal epochs, the number of (satellite, epoch) pairs where a healthy satellite transmitting the signal is above the cutoff, whether tracked or not. |

Presence counts follow the observation schema's [null rules](./observation-spec.md#46-missing-invalid-and-zero-values): a zero `phase` is a value and is counted; a missing or invalid `code` or `phase` is null and is not.

### 7.5 Satellite Signal

Key: `(station_id, time_bin, bin_duration, constellation, satellite, signal)`

|                          |                 5m                 |                 1h                 |                 1d                 |
| ------------------------ | :--------------------------------: | :--------------------------------: | :--------------------------------: |
| **Table**                | `satellite_signal_availability_5m` | `satellite_signal_availability_1h` | `satellite_signal_availability_1d` |
| **Rows per station-day** |              ~55,000               |               ~5,800               |                ~520                |

The finest grain. The observation row key is unique, so `observation_count` is also the satellite signal's distinct epoch count; no separate `epoch_count` is stored.

| Column                       | Type            | Required | Category            | Kind          | Description                                                                                                 |
| ---------------------------- | --------------- | -------- | ------------------- | ------------- | ----------------------------------------------------------------------------------------------------------- |
| `observation_count`          | `int64`         | **Yes**  | Intrinsic           | Additive      | Observation rows for the satellite signal in the bin, one per epoch tracked.                                |
| `code_count`                 | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows with non-null `code`.                                                                                  |
| `phase_count`                | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows with non-null `phase`.                                                                                 |
| `loss_of_lock_count`         | `int64`         | **Yes**  | Intrinsic           | Additive      | Rows where `loss_of_lock` is `true`.                                                                        |
| `first_epoch`                | `timestamp(us)` | **Yes**  | Intrinsic           | Mergeable     | Earliest epoch in the bin with a row for the satellite signal.                                              |
| `last_epoch`                 | `timestamp(us)` | **Yes**  | Intrinsic           | Mergeable     | Latest epoch in the bin with a row for the satellite signal.                                                |
| `integrity_hash`             | `int64`         | **Yes**  | Intrinsic           | Mergeable     | XOR of the integrity hashes of the satellite signal's observation rows.                                     |
| `doppler_count`              | `int64`         | No       | Intrinsic           | Additive      | Rows with non-null `doppler`.                                                                               |
| `snr_count`                  | `int64`         | No       | Intrinsic           | Additive      | Rows with non-null `snr`.                                                                                   |
| `snr`                        | `stats`         | No       | Intrinsic           | Mergeable     | Statistics of the non-null `snr` values (dB-Hz).                                                            |
| `expected_observation_count` | `int64`         | No       | Satellite-dependent | Time-additive | Nominal epochs in the bin at which the satellite is healthy, transmits the signal, and is above the cutoff. |

> [!NOTE]
> _Satellites and satellite signals that were expected but never tracked have no row at these grains, so their expected counts appear only in the constellation and signal grains. Use `expected_satellite_epoch_count` and `expected_observation_count` at those grains to measure completeness against the satellites in view._
>
> _For example, suppose healthy satellite G05 is above the cutoff for the whole 12:00 hour at a 30-second station, but an obstruction prevents the receiver from tracking it. G05 has no observation rows, so `satellite_availability_1h` has no G05 row for that hour, and its 120 expected epochs appear nowhere at the satellite grain. If every other GPS satellite was fully tracked, `SUM(epoch_count) ÷ SUM(expected_epoch_count)` over the satellite rows reports 100%. In `constellation_availability_1h`, G05's 120 (satellite, epoch) pairs are included in `expected_satellite_epoch_count` but not in `satellite_epoch_count`, so the GPS completeness ratio falls below 100%. The signal grain behaves the same way for each signal G05 transmits._
>
> _The satellite and satellite-signal expected counts therefore measure completeness of the passes that were tracked (e.g., late acquisition or early loss of lock), not whether every satellite in view was tracked. Identifying which satellites were missed requires computing the satellites in view from broadcast navigation; no availability table lists them (see [§11](#11-candidate-fields))._

## 8. Computation

Availability tables are a function of the stored observation and navigation tables, equivalent to a materialized view of them. They MUST reflect the observation rows as stored, after every deduplication, merge, late arrival, and deletion has been applied. An implementation that accumulates availability during ingest MUST guarantee the same result as computing it from the stored rows.

The following approach is recommended (non-normative):

- **Recompute affected bins.** Determine the affected (station, bin) pairs from the source tables' change metadata: the partition values and file-level `station_id` and `epoch` bounds of data and delete files added since the last processed snapshot. Recompute each affected bin completely from the stored rows rather than applying deltas. Complete recomputation is idempotent and safe to retry.
- **Remove emptied bins.** A bin whose observation rows have all been deleted MUST have its availability rows removed at every grain.
- **Fan out navigation changes.** A navigation change affects every station's bins within the record's validity window ([§5](#5-field-categories)).
- **Record the source state.** Each commit to an availability table records the source table snapshots it reflects (e.g., as snapshot properties). A restarted computation resumes from them, and consumers can determine which source state the availability tables describe.
- **Expose freshness.** Availability lags ingest by the computation cadence. Implementations should expose the most recent complete bin per table (a watermark) through the discovery interface, so that clients can distinguish data that is absent from data that is not yet reflected.

## 9. Consistency Invariants

For every `(station_id, time_bin, bin_duration)`, among tables of the same bin duration, where the columns compared are non-null on both sides:

- **Additive columns** of every coarser grain MUST equal the `SUM` over the matching rows of any finer grain that is materialized at the same bin duration.
- **Lists** MUST equal the distinct sorted values in the matching finer rows (e.g., `satellite_availability.tracked_signals` is the distinct `signal` values of the satellite's rows).
- **Hashes** MUST equal the `BIT_XOR` of the matching finer hashes, so `station_availability.integrity_hash` is the same XOR at every grain.
- **First and last epochs** MUST equal the `MIN` and `MAX` of the matching finer rows.
- **Epoch counts** MUST satisfy, for each row: the largest `epoch_count` (or, for satellite signals, `observation_count`) among the finer rows it contains ≤ its `epoch_count` ≤ `station_availability.epoch_count`.
- **Expected counts** at the constellation and signal grains MUST be at least the `SUM` of the matching expected counts at the satellite and satellite-signal grains, the difference being satellites expected but not tracked, when both are computed from the same broadcast navigation.

For every grain, each `_1h` and `_1d` row MUST equal the roll-up ([§6](#6-roll-up-rules)) of the shorter-duration rows of the same grain that it contains, where they are materialized.

The floating-point fields of `stats` columns are exempt from exact equality: a roll-up and a direct computation of the same bin may sum in different orders, so they need only agree to within floating-point rounding. Every other field, including the integer `count` of a `stats` column, MUST be exactly equal.

## 10. Synchronization

The [Synchronization Protocol](../../../sync-protocol.md) compares availability across data centers. Only **required intrinsic columns** are used. Optional columns, columns with external inputs, and floating-point statistics are not: their values depend on inputs that data centers may hold differently, or on summation order.

Verifiers MUST compare `observation_count` alongside `integrity_hash`: XOR cancels a pair of identical rows, so a duplicated row leaves the hash unchanged but changes the count. Because every grain carries both, a mismatched bin can be narrowed to a constellation, a satellite or signal, and finally a satellite signal before any observations are transferred.

Data centers that materialize different tables compare at a bin duration and grain both can produce: a data center holding shorter bins rolls them up ([§6](#6-roll-up-rules)) to match its peer. Narrowing stops at the finest grain and shortest bin duration the two have in common.

## 11. Candidate Fields

Columns considered for a future revision. They are not part of this version, and implementations MUST NOT add them under these names until they are defined.

- **Dilution of precision.** `pdop`, `hdop`, and `vdop` as `stats` columns (navigation-dependent, time-mergeable) at the station and constellation grains: the distribution over epochs of the DOP computed from the satellites tracked at each epoch, with the `count` field giving the number of epochs with enough satellites for a solution. To be deterministic, a definition must specify:
  - which satellites qualify (e.g., a non-null `code` observation, healthy, above the cutoff);
  - at the station grain, how receiver clock offsets between constellations are modelled (one clock unknown per constellation or a single clock), which changes both the DOP and the minimum number of satellites;
  - the observation weighting (e.g., unit weights or elevation-dependent).
- **Untracked satellites in view.** A satellite or satellite signal that was healthy and above the cutoff but never tracked has no row at its grain ([§7.5](#75-satellite-signal)), so satellite-grain completeness overstates tracking and missed satellites can be found only from broadcast navigation. The candidate is optional, navigation-dependent `untracked_*` lists alongside the `tracked_*` lists: `untracked_satellites` and `untracked_signals` at the constellation grain, `untracked_signals` at the satellite grain, and `untracked_satellites` at the signal grain. They roll up as `union(untracked) − union(tracked)` over the finer rows, so a satellite or signal tracked in any sub-bin is not untracked in the longer bin. Every list except the constellation grain's `untracked_satellites` also depends on the satellite metadata source ([§12](#12-open-questions)). Rows with zero counts for untracked satellites were considered and rejected: they would break the no-null-fill rule ([§2](#2-scope)), leave required columns such as `first_epoch` without a value, and, because they depend on navigation, could differ in existence between data centers.
- **Gap statistics.** `first_epoch` and `last_epoch` locate gaps at bin boundaries at any roll-up. Gap counts and longest-gap columns within bins would be mergeable with them, but are not yet defined.
- **Cycle slips and multipath.** Algorithmically detected cycle slips and code multipath statistics are widely used, but depend on detection thresholds and smoothing windows. They can be standardized only with a fully specified algorithm. TEQC's MP1 and MP2 (code minus a dual-frequency phase combination that cancels geometry and first-order ionosphere, with each arc's mean removed) are a familiar basis, and the arc breaks that bound them also yield a slip count. A standard would still need to specify the phase pair per constellation for non-GPS combinations and the tracking mode that supplies each phase; arc boundaries (e.g., at the GPS day, so 5-minute values remain consistent with their roll-ups); arc-break thresholds (gap length, loss of lock, geometry-free jump, minimum arc length); and whether an elevation mask applies, which would make the columns navigation-dependent.
- **Elevation-dependent signal strength.** Signal strength by elevation band, at the satellite-signal grain, would separate low-elevation weakness from receiver or antenna problems, at the cost of many columns.
- **Azimuth coverage.** Azimuth is circular, so the `stats` type does not apply: a pass through north yields a meaningless mean and a min–max spanning nearly 360°. Epoch counts per azimuth sector (e.g., twelve 30° sectors) at the satellite grain would be additive, roll up cleanly, and, accumulated over many bins, reveal where in the sky a station loses track (e.g., obstructions). Sector width, and whether counts are split by elevation band, are not yet decided.
- **Multi-frequency epochs.** Epochs where a satellite was observed on two or more frequency bands, the observations useful for geodetic processing, cannot be derived from `satellite_signal_availability`. A satellite-grain column would need to be computed from observation rows.
- **Station-specific masks.** Expected counts use a fixed 10° cutoff. Expected counts against each station's horizon mask may be added as separate optional columns.

## 12. Open Questions

- **Sampling-rate dimension.** The key cannot distinguish a station's 30 s and 1 Hz data streams. A stream or sampling-rate key column depends on the stream provenance revision of the observation schema, and must be settled before this key is relied on for synchronization.
- **Bins without data.** Absent bins have no row, so `SUM(expected_epoch_count)` over a window counts only bins with data and overstates completeness. A window with no data has no row from which to read `nominal_interval_s`.
- **Navigation provenance.** Navigation-dependent columns do not record which broadcast navigation they were computed from (e.g., a merged network file versus the station's own navigation messages). A per-row source column was considered and omitted: it has no sound roll-up when the bins being merged used different sources.
- **Satellite metadata source.** The source of record for which signals each satellite transmits is not yet designated.
