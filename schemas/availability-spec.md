# GNSS Availability Schema Specification

**Version:** 0.1.0

**Domain:** Storage & Data Access

## 1. Concept & Purpose

The **GNSS Availability Schema** is the foundational inventory layer of the IGS data lakehouse. Its sole purpose is to definitively answer the fundamental question: _"What data do we actually have?"_

Rather than forcing users to download legacy RINEX files to discover if a station tracked the Galileo E5a signal on a specific day, the Availability schema provides a highly queryable, columnar index of observation presence. It acts as the canonical source of truth for data center synchronization, web service inventory endpoints, and spatial-temporal data discovery.

## 2. Scope & Strict Boundaries

To maintain logical purity and a clear separation of concerns, this schema adheres to strict boundary conditions.

### What the Availability Schema IS:

- **Derived Strictly from Raw Data:** The fields in this schema are computed using _only_ the raw observation data streams (e.g., RINEX observation files or RTCM streams) and basic time mathematics.
- **A Count and Presence Index:** It records observation volumes (`obs_count`), expected temporal volumes (`expected_epoch_count`), and boolean presence indicators (e.g., which constellations, satellites, and signals were tracked).
- **An Inventory of Native Flags:** It counts native receiver-reported health bits, such as Loss of Lock Indicators (LLI), tracking them purely as an inventory of bits set by the hardware.

### What the Availability Schema IS NOT:

- **Not a Quality Assurance (QA) Product:** This schema contains no statistics evaluating the physical characteristics of the measurements (e.g., Signal-to-Noise Ratio, multipath combinations). Furthermore, algorithmically detected cycle slips (using geometry-free combinations) belong in QA; this schema only counts raw LLI bits.
- **Minimal External Dependencies:** Generating this schema requires no external geodetic products (no orbits, no clock corrections, no elevation masks). The one external input required is the station's nominal sampling rate, used only to compute `expected_epoch_count`. While calculating an _expected observation count_ (which satellite signals should theoretically be visible) requires orbit data and elevation masks, and thus belongs in QA, the expected epoch count is a simple function of sample rate and window size.

## 3. The Roll-Up Architecture

The schema is designed around a **Pre-Materialized Base Grain** (typically 5-minute time bins).

Because the schema contains only intrinsic counts and bitmasks, it supports mathematically perfect, arbitrary time roll-ups using standard SQL aggregation functions. Researchers and web services can instantly compute hourly, daily, or monthly availability without ever reprocessing the raw data:

- **Time Roll-up:** `SUM(obs_count)` across all 5-minute bins in a day yields the exact daily observation count.
- **Presence Roll-up:** `BIT_OR(constellation_mask)` across all bins in a day perfectly maps every GNSS system tracked by the receiver that day.

### 3.1 Time Bin Boundaries & Inclusivity

To prevent double-counting and ensure mathematically perfect roll-ups, all time bins in this schema operate on a **strictly half-open interval: `[start_time, end_time)**`.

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

| Field                  | Type            | Description                                                                                                                                                                                                          |
| ---------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `station_id`           | `string`        | The canonical 9-character IGS station identifier (e.g., `ALGO00CAN`).                                                                                                                                                |
| `time_bin`             | `timestamp(us)` | The start time of the aggregation window in GPS Time (e.g., `2024-01-01 12:05:00`).                                                                                                                                  |
| `epoch_count`          | `int32`         | The actual number of distinct observation epochs recorded within the time bin.                                                                                                                                       |
| `expected_epoch_count` | `int32`         | The theoretical number of epochs expected in this time bin, based solely on the station's nominal sampling rate.                                                                                                     |
| `obs_count`            | `int32`         | The total number of valid observations across all constellations within the time bin. Equal to `SUM` of `{constellation}.obs_count` across all constellation structs.                                                |
| `slip_count`           | `int32`         | The total number of LLI-flagged observations across all constellations within the time bin. Equal to `SUM` of `{constellation}.slip_count` across all constellation structs.                                         |
| `constellation_mask`   | `uint32`        | A bitmask representing which GNSS systems are present in this bin (e.g., Bit 0=GPS, Bit 1=GLONASS, Bit 2=Galileo), enabling rapid top-level filtering. Refer to [Constellation Mask](#a1-constellation-mask-uint32). |
| `av_hash`              | `uint64`        | The aggregated 64-bit XOR sum of all underlying observation hashes for this time bin. _(See the [Availability Hash Algorithm Specification](./availability-hash.md))._                                               |

### 4.2 Constellation Structs

For each supported GNSS constellation, the schema provides a dedicated nested struct containing the detailed inventory metrics for that specific system:

| Field                         | Type     | Description                                                                                                                                                                                                     |
| ----------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `{constellation}.obs_count`   | `int32`  | The total number of valid observations (code, phase, doppler) recorded for this constellation within the time bin. Summed into the root-level `obs_count`.                                                      |
| `{constellation}.slip_count`  | `int32`  | The total number of observations within this constellation where the receiver actively flagged the Loss of Lock Indicator (LLI) bit or reset the Time of Lock counter. Summed into the root-level `slip_count`. |
| `{constellation}.sat_mask`    | `uint64` | A 64-bit mask where each bit represents the presence of a specific PRN (e.g., Bit 1 = PRN 01).                                                                                                                  |
| `{constellation}.signal_mask` | `uint64` | A 64-bit mask representing the distinct RINEX 3 observation codes (e.g., `1C`, `2W`, `5Q`) present in the bin.                                                                                                  |

## Appendix A: Bitmask Definitions

To ensure cross-platform consistency and enable high-speed bitwise querying (e.g., `BIT_AND`, `BIT_OR`), all boolean presence flags are packed into standard integer bitmasks. Bits are indexed using standard zero-based, Little-Endian indexing (Bit 0 is the Least Significant Bit).

### A.1 Constellation Mask (`uint32`)

The `constellation_mask` is a root-level 32-bit unsigned integer. It uses the standard RINEX 3 constellation identifiers.

| Bit Index | RINEX Char | Constellation System            |
| --------- | ---------- | ------------------------------- |
| `0`       | `G`        | GPS                             |
| `1`       | `R`        | GLONASS                         |
| `2`       | `E`        | Galileo                         |
| `3`       | `C`        | BeiDou                          |
| `4`       | `J`        | QZSS                            |
| `5`       | `I`        | NavIC / IRNSS                   |
| `6`       | `S`        | SBAS                            |
| `7-31`    | -          | _Reserved for future expansion_ |

_Example:_ A bin containing only GPS and Galileo data would have Bit 0 and Bit 2 set, resulting in an integer value of `5` ($2^0 + 2^2$).

### A.2 Satellite Mask (`uint64`)

The `sat_mask` is a 64-bit unsigned integer located inside each constellation struct. It maps directly to the satellite PRN (or Slot Number for GLONASS).

To map a PRN to a bit index, use the formula: `Bit Index = PRN - 1`.

| Bit Index | PRN / Slot |
| --------- | ---------- |
| `0`       | PRN 01     |
| `1`       | PRN 02     |
| `...`     | ...        |
| `62`      | PRN 63     |
| `63`      | PRN 64     |

#### PRN > 64 Overflow Strategy (Schema Evolution)

To maintain the query performance of native 64-bit CPU instructions (e.g., `BIT_OR()` aggregations in SQL), this specification deliberately caps the primary `sat_mask` at PRN 64.

Because metrics are isolated within constellation-specific structs, this ceiling is handled gracefully via **schema evolution**. If a constellation (such as BeiDou or future LEO PNT systems) broadcasts a PRN greater than 64, the schema for that specific constellation struct will be evolved in a minor version update to include an extension mask:

- `sat_mask_65_128` (`uint64`): Handles PRNs 65 through 128, where `Bit Index = PRN - 65`.

Query engines reading legacy data files will natively interpret the missing `sat_mask_65_128` column as `NULL` (logical `0`), ensuring absolute backward compatibility without requiring data backfilling.

### A.3 Signal Mask (`uint64`)

The `signal_mask` is a 64-bit unsigned integer located inside each constellation struct. It tracks the presence of distinct RINEX 3 observation codes (Band + Attribute, e.g., `1C`, `2W`).

Because this mask is scoped _per constellation struct_, the bits are mapped according to the specific signals broadcast by that constellation.

#### GPS Signal Mapping (`gps.signal_mask`)

| Bit Index | RINEX Code | Description                                              |
| --------- | ---------- | -------------------------------------------------------- |
| `0`       | `1C`       | L1 C/A                                                   |
| `1`       | `1W`       | L1 Z-tracking / AS                                       |
| `2`       | `2W`       | L2 Z-tracking / AS                                       |
| `3`       | `2C`       | L2 C/A                                                   |
| `4`       | `2L`       | L2C (L)                                                  |
| `5`       | `2S`       | L2C (M)                                                  |
| `6`       | `2X`       | L2C (M+L)                                                |
| `7`       | `5I`       | L5 (I)                                                   |
| `8`       | `5Q`       | L5 (Q)                                                   |
| `9`       | `5X`       | L5 (I+Q)                                                 |
| `10-63`   | -          | _Reserved for additional/future GPS signals (e.g., L1C)_ |

#### Galileo Signal Mapping (`galileo.signal_mask`)

| Bit Index | RINEX Code | Description                                      |
| --------- | ---------- | ------------------------------------------------ |
| `0`       | `1A`       | E1 A (PRS)                                       |
| `1`       | `1B`       | E1 B (I/NAV)                                     |
| `2`       | `1C`       | E1 C (No Data)                                   |
| `3`       | `1X`       | E1 B+C                                           |
| `4`       | `5I`       | E5a I                                            |
| `5`       | `5Q`       | E5a Q                                            |
| `6`       | `5X`       | E5a I+Q                                          |
| `7`       | `7I`       | E5b I                                            |
| `8`       | `7Q`       | E5b Q                                            |
| `9`       | `7X`       | E5b I+Q                                          |
| `10`      | `8I`       | E5 (a+b) I                                       |
| `11`      | `8Q`       | E5 (a+b) Q                                       |
| `12`      | `8X`       | E5 (a+b) I+Q                                     |
| `13`      | `6A`       | E6 A (PRS)                                       |
| `14`      | `6B`       | E6 B (C/NAV)                                     |
| `15`      | `6C`       | E6 C (No Data)                                   |
| `16`      | `6X`       | E6 B+C                                           |
| `17-63`   | -          | _Reserved for additional/future Galileo signals_ |

_(Note to implementers: GLONASS, BeiDou, and QZSS signal mappings follow this exact pattern and will be fully enumerated in the final release of this specification)._
