# GNSS Availability Schema Specification

**Version:** 1.0.0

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

### 3.2 Explicit Bin Duration

While the schema defines time bins using a half-open interval `[start_time, end_time)`, the **end of the interval is currently implicit**, derived from the implementation-specific bin size (e.g., 5 minutes).

To improve clarity, interoperability, and eliminate ambiguity across independent implementations, the schema should explicitly define the bin duration.

* **Removes ambiguity:** Consumers can deterministically compute `end_time = time_bin + bin_duration`
* **Ensures interoperability:** Different systems (Spark, Trino, Arrow, custom pipelines) interpret bins identically
* **Decouples logic from convention:** Avoids hardcoding assumptions like “5-minute bins”
* **Supports future flexibility:** Enables mixed-resolution datasets (e.g., 1-min, 5-min, hourly) without schema changes

## 4. Schema Definition

To maximize performance in columnar storage formats (Apache Iceberg / Parquet) and streamable IPC formats (Apache Arrow), the schema organizes availability metrics into root-level summary fields and nested structs partitioned by GNSS constellation.

### 4.1 Root Fields (Partitioning & Top-Level Summary)

These columns serve as the primary routing indices and provide high-level summaries, allowing query engines to evaluate data completeness without opening the nested structs.

| Field                  | Type            | Description                                                                                                                                                                                                          |
| ---------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `station_id`           | `string`        | The canonical 9-character IGS station identifier (e.g., `ALGO00CAN`).                                                                                                                                                |
| `time_bin`             | `timestamp(us)` | The start time of the aggregation window in GPS Time (e.g., `2024-01-01 12:05:00`).                                                                                                                                  |
| `bin_duration`         | `int32`         | The duration of the aggregation window in seconds (e.g., `300` for 5-minute bins).                                                                                                                                   |
| `epoch_count`          | `int32`         | The actual number of distinct observation epochs recorded within the time bin.                                                                                                                                       |
| `expected_epoch_count` | `int32`         | The theoretical number of epochs expected in this time bin, based solely on the station's nominal sampling rate.                                                                                                     |
| `obs_count`            | `int32`         | The total number of valid observations across all constellations within the time bin. Equal to `SUM` of `{constellation}.obs_count` across all constellation structs.                                                |
| `slip_count`           | `int32`         | The total number of LLI-flagged observations across all constellations within the time bin. Equal to `SUM` of `{constellation}.slip_count` across all constellation structs.                                         |
| `constellation_mask`   | `uint32`        | A bitmask representing which GNSS systems are present in this bin (e.g., Bit 0=GPS, Bit 1=GLONASS, Bit 3=Galileo), enabling rapid top-level filtering. Refer to [Constellation Mask](#a1-constellation-mask-uint32). |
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

The `constellation_mask` is a root-level 32-bit unsigned integer.

| Bit Index | Constellation System            |
| --------- | ------------------------------- |
| `0`       | GPS                             |
| `1`       | GLONASS                         |
| `2`       | SBAS                            |
| `3`       | Galileo                         |
| `4`       | BeiDou                          |
| `5`       | QZSS                            |
| `6`       | NavIC / IRNSS                   |
| `7-31`    | _Reserved for future expansion_ |

_Example:_ A bin containing only GPS and Galileo data would have Bit 0 and Bit 3 set, resulting in an integer value of `9` ($2^0 + 2^3$).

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

The `signal_mask` is a 64-bit unsigned integer located inside each constellation struct. It tracks the presence of distinct RINEX 4.02 observation codes (Band + Attribute, e.g., `1C`, `2W`).

Because this mask is scoped _per constellation struct_, the bits are mapped according to the specific signals broadcast by that constellation.

#### GPS Signal Mapping (`gps.signal_mask`)

| Bit Index | RINEX Code | Description                              |
| --------- | ---------- | ---------------------------------------- |
| `0`       | `1C`       | L1 C/A                                   |
| `1`       | `1S`       | L1C (D)                                  |
| `2`       | `1L`       | L1C (P)                                  |
| `3`       | `1X`       | L1C (D+P)                                |
| `4`       | `1P`       | L1 P (AS off)                            |
| `5`       | `1W`       | L1 Z-tracking / AS                       |
| `6`       | `1Y`       | L1 Y                                     |
| `7`       | `1M`       | L1 M                                     |
| `8`       | `1N`       | L1 codeless                              |
| `9`       | `1R`       | L1 M (RMP antenna)                       |
| `10`      | `2C`       | L2 C/A                                   |
| `11`      | `2D`       | L1(C/A) + (P2-P1) (semi-codeless)        |
| `12`      | `2S`       | L2C (M)                                  |
| `13`      | `2L`       | L2C (L)                                  |
| `14`      | `2X`       | L2C (M+L)                                |
| `15`      | `2P`       | L2 P (AS off)                            |
| `16`      | `2W`       | L2 Z-tracking / AS                       |
| `17`      | `2Y`       | L2 Y                                     |
| `18`      | `2M`       | L2 M                                     |
| `19`      | `2N`       | L2 codeless                              |
| `20`      | `2R`       | L2 M (RMP antenna)                       |
| `21`      | `5I`       | L5 I                                     |
| `22`      | `5Q`       | L5 Q                                     |
| `23`      | `5X`       | L5 I+Q                                   |
| `24-63`   | -          | _Reserved for additional/future signals_ |

#### GLONASS Signal Mapping (`glonass.signal_mask`)

| Bit Index | RINEX Code | Description       |
| --------- | ---------- | ----------------- |
| `0`       | `1C`       | G1 C/A            |
| `1`       | `1P`       | G1 P              |
| `2`       | `4A`       | G1a L1OCd         |
| `3`       | `4B`       | G1a L1OCp         |
| `4`       | `4X`       | G1a L1OCd + L1OCp |
| `5`       | `2C`       | G2 C/A            |
| `6`       | `2P`       | G2 P              |
| `7`       | `6A`       | G2a L2CSI         |
| `8`       | `6B`       | G2a L2OCp         |
| `9`       | `6X`       | G2a L2CSI + L2OCp |
| `10`      | `3I`       | G3 I              |
| `11`      | `3Q`       | G3 Q              |
| `12`      | `3X`       | G3 I+Q            |
| `13-63`   | -          | _Reserved_        |

#### Galileo Signal Mapping (`galileo.signal_mask`)

| Bit Index | RINEX Code | Description                                      |
| --------- | ---------- | ------------------------------------------------ |
| `0`       | `1A`       | E1 A (PRS)                                       |
| `1`       | `1B`       | E1 B (OS data / I/NAV)                           |
| `2`       | `1C`       | E1 C (OS pilot)                                  |
| `3`       | `1X`       | E1 B+C                                           |
| `4`       | `1Z`       | E1 A+B+C                                         |
| `5`       | `5I`       | E5a I (F/NAV OS)                                 |
| `6`       | `5Q`       | E5a Q (no data)                                  |
| `7`       | `5X`       | E5a I+Q                                          |
| `8`       | `7I`       | E5b I (I/NAV OS/CS/SoL)                          |
| `9`       | `7Q`       | E5b Q (no data)                                  |
| `10`      | `7X`       | E5b I+Q                                          |
| `11`      | `8I`       | E5 (E5a+E5b) I                                   |
| `12`      | `8Q`       | E5 (E5a+E5b) Q                                   |
| `13`      | `8X`       | E5 (E5a+E5b) I+Q                                 |
| `14`      | `6A`       | E6 A (PRS)                                       |
| `15`      | `6B`       | E6 B (C/NAV CS)                                  |
| `16`      | `6C`       | E6 C (no data)                                   |
| `17`      | `6X`       | E6 B+C                                           |
| `18`      | `6Z`       | E6 A+B+C                                         |
| `19-63`   | -          | _Reserved for additional/future Galileo signals_ |

#### SBAS Signal Mapping (`sbas.signal_mask`)

| Bit Index | RINEX Code | Description |
| --------- | ---------- | ----------- |
| `0`       | `1C`       | L1 C/A      |
| `1`       | `5I`       | L5 I        |
| `2`       | `5Q`       | L5 Q        |
| `3`       | `5X`       | L5 I+Q      |
| `4-63`    | -          | _Reserved_  |

#### QZSS Signal Mapping (`qzss.signal_mask`)

_Note: L1Sb (`1B`) is excluded. RINEX 4.02 Table 14 assigns no QZSS-specific observation codes for L1Sb; receivers tracking this signal use the SBAS observation codes._

| Bit Index | RINEX Code | Description           |
| --------- | ---------- | --------------------- |
| `0`       | `1C`       | L1 C/A                |
| `1`       | `1E`       | L1 C/B                |
| `2`       | `1S`       | L1C (D)               |
| `3`       | `1L`       | L1C (P)               |
| `4`       | `1X`       | L1C (D+P)             |
| `5`       | `1Z`       | L1S / L1-SAIF         |
| `6`       | `2S`       | L2C (M)               |
| `7`       | `2L`       | L2C (L)               |
| `8`       | `2X`       | L2C (M+L)             |
| `9`       | `5I`       | L5 I (Block I+II)     |
| `10`      | `5Q`       | L5 Q (Block I+II)     |
| `11`      | `5X`       | L5 I+Q (Block I+II)   |
| `12`      | `5D`       | L5S(I) (Block II)     |
| `13`      | `5P`       | L5S(Q) (Block II)     |
| `14`      | `5Z`       | L5S(I+Q) (Block II)   |
| `15`      | `6S`       | L6D (Block I LEX)     |
| `16`      | `6L`       | L6P (Block I LEX)     |
| `17`      | `6X`       | L6(D+P) (Block I LEX) |
| `18`      | `6E`       | L6E (Block II)        |
| `19`      | `6Z`       | L6(D+E) (Block II)    |
| `20-63`   | -          | _Reserved_            |

#### BeiDou Signal Mapping (`beidou.signal_mask`)

| Bit Index | RINEX Code | Description                    |
| --------- | ---------- | ------------------------------ |
| `0`       | `2I`       | B1 I (BDS-2/3)                 |
| `1`       | `2Q`       | B1 Q                           |
| `2`       | `2X`       | B1 I+Q                         |
| `3`       | `1D`       | B1C Data (BDS-3)               |
| `4`       | `1P`       | B1C Pilot (BDS-3)              |
| `5`       | `1X`       | B1C Data+Pilot (BDS-3)         |
| `6`       | `1S`       | B1A Data (BDS-3)               |
| `7`       | `1L`       | B1A Pilot (BDS-3)              |
| `8`       | `1Z`       | B1A Data+Pilot (BDS-3)         |
| `9`       | `5D`       | B2a Data (BDS-3)               |
| `10`      | `5P`       | B2a Pilot (BDS-3)              |
| `11`      | `5X`       | B2a Data+Pilot (BDS-3)         |
| `12`      | `7I`       | B2 I (BDS-2)                   |
| `13`      | `7Q`       | B2 Q                           |
| `14`      | `7X`       | B2 I+Q                         |
| `15`      | `7D`       | B2b Data (BDS-3)               |
| `16`      | `7P`       | B2b Pilot (BDS-3)              |
| `17`      | `7Z`       | B2b Data+Pilot (BDS-3)         |
| `18`      | `8D`       | B2(B2a+B2b) Data (BDS-3)       |
| `19`      | `8P`       | B2(B2a+B2b) Pilot (BDS-3)      |
| `20`      | `8X`       | B2(B2a+B2b) Data+Pilot (BDS-3) |
| `21`      | `6I`       | B3 I (BDS-2/3)                 |
| `22`      | `6Q`       | B3 Q                           |
| `23`      | `6X`       | B3 I+Q                         |
| `24`      | `6D`       | B3A Data (BDS-3)               |
| `25`      | `6P`       | B3A Pilot (BDS-3)              |
| `26`      | `6Z`       | B3A Data+Pilot (BDS-3)         |
| `27-63`   | -          | _Reserved_                     |

#### NavIC / IRNSS Signal Mapping (`irnss.signal_mask`)

| Bit Index | RINEX Code | Description     |
| --------- | ---------- | --------------- |
| `0`       | `1D`       | L1 Data         |
| `1`       | `1P`       | L1 Pilot        |
| `2`       | `1X`       | L1 Data+Pilot   |
| `3`       | `5A`       | L5 A SPS        |
| `4`       | `5B`       | L5 B RS (D)     |
| `5`       | `5C`       | L5 C RS (P)     |
| `6`       | `5X`       | L5 B+C          |
| `7`       | `9A`       | S-Band A SPS    |
| `8`       | `9B`       | S-Band B RS (D) |
| `9`       | `9C`       | S-Band C RS (P) |
| `10`      | `9X`       | S-Band B+C      |
| `11-63`   | -          | _Reserved_      |
