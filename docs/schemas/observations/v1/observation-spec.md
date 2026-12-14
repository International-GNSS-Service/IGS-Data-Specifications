# GNSS Observations Schema

**Version:** 0.1.0 (draft)

**Domain:** Storage & Data Access

## 1. Concept & Purpose

The **GNSS Observations Schema** defines the canonical, analysis-ready data model for scalable GNSS observation storage and access. Its objective is to preserve the full information content of legacy exchange formats (RINEX, RTCM) while enabling efficient subsetting, massive parallel processing, and long-term sustainability.

Historically, GNSS data has been distributed in fixed file segments (e.g., daily or hourly RINEX files) where observations are encoded in wide, variable-length text rows. This schema replaces that paradigm with a strict **Columnar Data Lakehouse** approach. By abstracting the physical storage (e.g., Apache Iceberg, Parquet, or Arrow IPC) from the logical model, it allows researchers to bring distributed compute clusters directly to the data, completely eliminating text-format parsing during analysis.

## 2. Long Columnar Structure

The core architectural decision of this schema is the adoption of a **"Long" Data Structure**.

Instead of a "wide" structure where a single row contains an epoch and dozens of columns for every possible signal, this schema represents **one row per epoch-constellation-satellite-signal observation**.

Each record is uniquely identified by the compound dimension:

`(station_id, epoch, constellation, satellite, signal)`

## 3. Scope

This schema defines the canonical observation data model. To maintain reproducibility and prevent data mutation, it strictly decouples observations from adjacent concerns:

### What This Schema Covers:

- **Observations:** The complete scientific payload (pseudorange, carrier phase, Doppler, SNR) with all receiver-reported health flags, stored in a long columnar format at the individual epoch-satellite-signal grain.

### What This Schema Does NOT Cover:

- **Metadata:** Station metadata (sitelogs), processing provenance, and algorithmic quality control metrics are stored independently and versioned. They are joined to this observation table at query time, never embedded in it.

## 4. Schema Definition

The following fields define the canonical exchange and storage schema.

### 4.1 Identifiers & Provenance

Currently, this specification uses a single, global identifier for spatial origin. _(Note: Advanced identifier federation and stream provenance will be addressed in future revisions of this specification)._

| Field        | Type     | Required | Description                                                                                      |
| ------------ | -------- | -------- | ------------------------------------------------------------------------------------------------ |
| `station_id` | `string` | **Yes**  | The globally unique and immutable station identifier (e.g., the 9-character IGS ID `ALGO00CAN`). |

### 4.2 Time & Synchronization

Time is strictly defined in GPS Time to avoid UTC leap-second anomalies during time-series analysis.

| Field           | Type            | Required | Description                                                                                                                                                         |
| --------------- | --------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `epoch`         | `timestamp(us)` | **Yes**  | The base timestamp in GPS Time (microsecond precision aligned with Iceberg/Arrow, e.g., `2026-02-24 00:00:00.000000`).                                              |
| `epoch_frac_ps` | `int32`         | **Yes**  | Picosecond remainder within the microsecond of `epoch` (range: `0–999,999`). Ensures lossless compatibility with the picosecond precision introduced in RINEX 4.02. |
| `clock_offset`  | `decimal(15, 12)` | No       | Receiver clock offset in seconds, if calculated/provided by the receiver: a quantum of 1 ps (RINEX's `F15.12` resolution), range ±1000 s. See [Fixed-point measurements](#fixed-point-measurements). |

### 4.3 Observation Dimensions

These fields define the specific target and signal of the measurement.

| Field           | Type     | Required | Description                                                                                                                                                                   |
| --------------- | -------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `constellation` | `string` | **Yes**  | Canonical constellation identifier. See [Satellite Identifiers](../../../conventions/satellite-identifiers.md).                                                                                    |
| `satellite`     | `int32`  | **Yes**  | Logical broadcast index within the constellation. See [Satellite Identifiers](../../../conventions/satellite-identifiers.md).                                                                      |
| `signal`        | `string` | **Yes**  | 2-character signal code derived from the RINEX 3/4 observation code (e.g., `1C`, `2W`, `5Q`). See [The `signal` Code](#the-signal-code) below.                                |
| `fcn`           | `int32`  | No       | Frequency Channel Number of an FDMA signal (e.g., GLONASS `-7` to `+6`). Populated for FDMA signals when it can be determined, since their phase and Doppler cannot be interpreted without it. Null for CDMA signals. See [The `fcn` Field](#the-fcn-field) below. |

This schema stores `constellation` and `satellite` as separate columns rather than a single RINEX-style Space Vehicle Identifier (SVID). When ingesting RINEX observation files, producers must decode each file's SVID and normalize to the canonical `(constellation, satellite)` pair per [Satellite Identifiers](../../../conventions/satellite-identifiers.md).

#### The `signal` Code

RINEX 3/4 identifies every observation with a three-character code composed of three positional components:

| Position | Name          | Description                                                                                          | Examples           |
| -------- | ------------- | ---------------------------------------------------------------------------------------------------- | ------------------ |
| 1st      | **Type**      | The observable type: pseudorange (`C`), carrier phase (`L`), Doppler (`D`), or SNR (`S`).            | `C`, `L`, `D`, `S` |
| 2nd      | **Band**      | The frequency band digit, constellation-dependent (e.g., `1` = L1/G1/E1, `2` = L2/G2, `5` = L5/E5a). | `1`, `2`, `5`, `7` |
| 3rd      | **Attribute** | The tracking mode or channel (e.g., `C` = C/A, `W` = Z-tracking, `Q` = pilot, `L` = L2C long code).  | `C`, `W`, `P`, `Q` |

For example, `C1W` is a pseudorange (`C`) on band 1 (`1`) using Z-tracking (`W`).

This schema's long columnar structure already separates the observable type into dedicated columns (`code`, `phase`, `doppler`, `snr`), so the first character is redundant. The `signal` field therefore stores only the **band + attribute** pair — the second and third characters — as a 2-character code (e.g., `1W`, `2W`, `5Q`).

> [!NOTE]
> _Refer to **§5.2.17 Observation Codes** in the [RINEX 4.02 format specification](https://files.igs.org/pub/data/format/rinex_4.02.pdf) for more detail on the three-character code._

> [!NOTE]
> _Legacy RINEX 2.11 codes lack the attribute character and must be resolved to a concrete `signal` value, see [Appendix A](#appendix-a-rinex-211-signal-code-mapping)._

#### The `fcn` Field

FDMA constellations transmit each satellite's signals on a separate carrier frequency within a band. The `fcn` field records which one: the carrier frequency is the band's base frequency plus `fcn` times the band's channel spacing, both defined by the constellation (e.g., GLONASS G1: 1602 MHz + `fcn` × 562.5 kHz; G2: 1246 MHz + `fcn` × 437.5 kHz). Without it, FDMA carrier phase and Doppler cannot be converted to distance or velocity.

Producers decode `fcn` from the source when the source carries it:

| Source                  | Location                                                                                                   |
| ----------------------- | ---------------------------------------------------------------------------------------------------------- |
| RINEX 3/4 observation   | `GLONASS SLOT / FRQ #` header record, which maps each slot to its channel for the whole file.              |
| RTCM 3 MSM5, MSM7       | Extended satellite information (DF419): `0`–`13` map to `-7`–`+6`; `14`–`15` mean unknown.                 |
| RTCM 3 legacy 1009–1012 | GLONASS satellite frequency channel number (DF040): `0`–`20` map to `-7`–`+13`.                            |
| SBF `MeasEpoch`         | `FreqNr`, offset by `8`.                                                                                   |
| SBF `Meas3Ranges`       | GLONASS frequency number list, offset by `8`.                                                              |

RINEX 2 observation files, RINEX 3/4 files without a `GLONASS SLOT / FRQ #` record, and RTCM 3 MSM4 and MSM6 messages do not carry `fcn`. For these, producers resolve it from broadcast FDMA navigation data or satellite metadata valid at the observation epoch.

- **CDMA signals:** `fcn` MUST be null.
  - For GLONASS, only bands `1` and `2` are FDMA; the CDMA signals on bands `3`, `4`, and `6` have a null `fcn`.
- **FDMA signals:** `fcn` MUST be populated when it can be determined. Producers take it from the source when the source carries it, and otherwise resolve it as above.
- **Unresolved channels:** If `fcn` cannot be determined at ingest, producers write it as null and keep every measurement.
- **Repair:** A null `fcn` MAY later be filled in from another source, such as navigation data or satellite metadata obtained after ingest. This changes the row's integrity hash, so copies that have and have not been repaired differ until both hold the value.

### 4.4 The Measurements (Observables)

The core scientific payload. Nulls are explicitly permitted, as a receiver may track Code without successfully locking onto Carrier Phase.

| Field     | Type             | Required | Description                                                                                |
| --------- | ---------------- | -------- | ------------------------------------------------------------------------------------------ |
| `phase`   | `decimal(15, 4)` | No       | Carrier phase observation (Cycles).                                                        |
| `code`    | `decimal(13, 4)` | No       | Pseudorange observation (Meters).                                                          |
| `doppler` | `decimal(11, 4)` | No       | Doppler observation (Hz).                                                                  |
| `snr`     | `decimal(7, 4)`  | No       | Raw signal-to-noise ratio / Carrier-to-noise density ($C/N_0$ in dB-Hz).                   |
| `ssi`     | `uint8`          | No       | Legacy Signal Strength Indicator. A qualitative integer (1-9) preserved from legacy RINEX. |

#### Fixed-point measurements

`phase`, `code`, `doppler` and `snr` are fixed-point decimals with four fractional digits: a quantum of 10⁻⁴ cycles, metres, Hz or dB-Hz. `lock_time` (1 ms, `decimal(11, 3)`) and `clock_offset` (1 ps, `decimal(15, 12)`) are fixed-point at their sources' resolution. See [ADR-002](../../../decisions/ADR-002/index.md).

- **Quantize at decode.** Producers MUST compute each value as the source's exact value rounded half to even to the field's quantum, without a floating-point intermediate. The exact value is the rational number defined by the source format's fields (integer fields and their resolutions). For sources that carry IEEE 754 doubles, it is the exact binary value of the double; for decimal text (RINEX), it is the text.
- **One integer.** Every encoding carries the same scaled integer, the value × 10^scale (× 10,000 for the four measurements), and the [Integrity Hash](./integrity-hash.md) hashes the measurements' integers. In Parquet and Iceberg the columns are `decimal(p, s)`; in Arrow they are `decimal32(p, s)` for `p ≤ 9` (`snr`) and `decimal64(p, s)` for `10 ≤ p ≤ 18` (`phase`, `code`, `doppler`, `lock_time`, `clock_offset`). Any standard encoding of these types is acceptable.
- **Range.** The precisions cover every physical value, including low Earth orbit PNT and signals of opportunity up to E band (86 GHz) and receivers at cislunar distances, with room for exact addition and subtraction within 64-bit decimal arithmetic in common query engines. A value whose magnitude exceeds its precision cannot be represented and MUST be written as null.

### 4.5 Health Flags & Indicators

Legacy bit-packed integer flags and encoded streams are explicitly decoded into native, physically meaningful columns. This allows for rapid SQL filtering without requiring researchers to implement complex RTCM/RINEX decoding tables in their queries, while enumerations are preserved natively.

| Field                  | Type      | Required | Description                                                                                                                                                                                                                                             |
| ---------------------- | --------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `loss_of_lock`         | `bool`    | **Yes**  | Explicit Loss of Lock Indicator. Unpacked from RINEX LLI (Bit 0), or inferred from lock-time resets: RTCM `lock_time_indicator`, SBF MeasEpoch `LockTime` of `0`, or SBF Meas3 slip-counter (`lockCount`) transitions in the Meas3PP block. Without Meas3PP, Meas3 loss of lock can only be inferred from the coarse lock-time indicator, which may miss slips; Meas3 producers should log Meas3PP. |
| `half_cycle_ambiguity` | `bool`    | **Yes**  | Half-cycle ambiguity indicator. Unpacked from RINEX LLI (Bit 1), RTCM DF420, SBF MeasEpoch `ObsInfo` (Bit 2), or an SBF Meas3 lock-time indicator of `0`.                                                                                                                       |
| `boc_tracking`         | `bool`    | **Yes**  | Indicates BOC-tracking of an MBOC-modulated signal (which may suffer from increased noise). Unpacked from RINEX LLI (Bit 2).                                                                                                                            |
| `lock_time`            | `decimal(11, 3)` | No       | Continuous carrier-phase tracking lock time in seconds, with a quantum of 1 ms; every known source reports whole milliseconds or seconds. Range up to 10⁸ s (about 3.2 years). Decoded from the source's lock-time encoding (e.g., RTCM `lock_time_indicator` DF402/DF407, SBF MeasEpoch `LockTime`, SBF Meas3 lock-time indicator) so the data is physically meaningful at query time. Resolution is limited by the source encoding, which is often bucketed. Null when the source does not report lock time or reports it as unknown. _(Must be re-encoded according to the target format's range mappings if streaming back to legacy formats)._ |
| `epoch_flag`           | `uint8`   | No       | Epoch event flag as defined in the RINEX specification enumeration (e.g., 0 = OK, 1 = Power Failure, 2 = Start Moving Antenna, 3 = New Site Occupation, 5 = External Event).                                                                            |

### 4.6 Missing, Invalid, and Zero Values

Null is the only representation of a missing value. Every field that is not required is nullable.

These rules govern data exchanged in this schema, in any encoding this specification defines (e.g., Arrow, Parquet, Protobuf, or JSON). How an implementation represents values internally, in memory or in its own storage, is out of scope.

- **Null** means the source did not report the value, or reported it as invalid.
- **Zero is a value.** A value of `0.0` is exchanged as zero, never as null (`-0.0` is equal to `0.0`). Conversely, producers MUST NOT use zero, or any other sentinel value, to mean "not reported".
- **Source markers become null.** Producers MUST convert a source format's missing or invalid markers to null. For example:
  - RINEX: blank fields, and observations of `0.0`, which RINEX defines as missing. A blank or `0` signal strength indicator is a null `ssi`.
  - RTCM MSM: the reserved invalid values of the measurement fields.
  - SBF: "Do-Not-Use" values.
- **Zero `code` and `snr` are invalid.** A pseudorange or carrier-to-noise density of `0.0` is not physically possible for a tracked signal. Producers MUST write such values as null.
- **Non-finite values** (`NaN`, `+Inf`, `-Inf`) MUST NOT be exchanged. Producers write null instead.

> [!NOTE]
> _Because RINEX writes missing observations as `0.0`, a zero `phase` or `doppler` cannot be preserved when writing RINEX: it reads back as null._

### 4.7 Vendor-Defined Fields

Data centers MAY add vendor-defined fields in an `x_{vendor}` struct under the rules of [Schema Extensibility](../../README.md#schema-extensibility). They are not part of the row key `(station_id, epoch, constellation, satellite, signal)` or of the [Integrity Hash](./integrity-hash.md), and a row with every vendor-defined field null is a complete observation.

---

## Appendix A: RINEX 2.11 Signal Code Mapping

### A.1 The Problem

RINEX 2.11 uses only a two-character observation descriptor (e.g., `P1`, `L2`) composed of an observable type and a band digit. Unlike RINEX 3/4 (see [Section 4.3](#the-signal-code)), no attribute character exists. This creates a fundamental ambiguity: a column labeled `L2` could contain L2C (civil) or L2W (semicodeless Z-tracking) observations depending on the receiver and its configuration. The RINEX 2.11 format provides no mechanism to resolve this at the file level.

Because this schema requires every row to carry a concrete `signal` value, ingesting RINEX 2.11 data requires a deterministic mapping from the legacy codes to RINEX 3/4 signal codes. The mapping below documents default assumptions to apply **only when a RINEX 2.11 file is the sole available source**. When better information exists, it should be used instead:

- **Receiver binary data** (e.g., Septentrio SBF, Trimble T0x) carries the full signal identity and can be converted to unambiguous RINEX 3/4 codes without assumptions.
- **A priori knowledge** of the receiver configuration or station setup (e.g., from sitelogs or operator documentation) can be used to assign the correct attribute directly.

### A.2 Default Mapping Tables

These tables define the assumed RINEX 3/4 signal code for each RINEX 2.11 observation code, per constellation. The mapping applies identically across all measurement types (pseudorange, carrier phase, Doppler, SNR) — only the resolved `signal` value is shown.

#### GPS

| RINEX 2 Code | RINEX 3 Equivalent | Resolved `signal` | Rationale                                         |
| ------------ | ------------------ | ----------------- | ------------------------------------------------- |
| `C1`         | `x1C`              | `1C`              | C/A code on L1.                                   |
| `P1`         | `x1W`              | `1W`              | P(Y)-code / Z-tracking on L1 under Anti-Spoofing. |
| `C2`         | `x2L`              | `2L`              | L2C civil long code.                              |
| `P2`         | `x2W`              | `2W`              | P(Y)-code / Z-tracking on L2 under Anti-Spoofing. |
| `x5`         | `x5Q`              | `5Q`              | L5 Q-channel (pilot).                             |
| `x1` (L,D,S) | `x1C`              | `1C`              | Phase/Doppler/SNR assumed C/A on L1.              |
| `x2` (L,D,S) | `x2W`              | `2W`              | Phase/Doppler/SNR assumed Z-tracking on L2.       |

> [!IMPORTANT]
> **Key decision:** GPS `P1`/`P2` map to the `W` (Z-tracking) attribute, not `P`, because the vast majority of legacy GPS RINEX 2 files were produced by geodetic receivers operating under Anti-Spoofing, where the receiver reconstructs the P-code via codeless or semicodeless techniques — which RINEX 3 designates as `W`.

#### GLONASS

| RINEX 2 Code | RINEX 3 Equivalent | Resolved `signal` | Rationale                            |
| ------------ | ------------------ | ----------------- | ------------------------------------ |
| `C1`         | `x1C`              | `1C`              | Standard-accuracy C/A code on G1.    |
| `P1`         | `x1P`              | `1P`              | High-accuracy P-code on G1.          |
| `C2`         | `x2C`              | `2C`              | C/A code on G2.                      |
| `P2`         | `x2P`              | `2P`              | High-accuracy P-code on G2.          |
| `x1` (L,D,S) | `x1C`              | `1C`              | Phase/Doppler/SNR assumed C/A on G1. |
| `x2` (L,D,S) | `x2C`              | `2C`              | Phase/Doppler/SNR assumed C/A on G2. |

> [!IMPORTANT]
> **Key decision:** GLONASS `P1`/`P2` map to the `P` attribute (not `W`), because GLONASS does not employ Anti-Spoofing and receivers track the P-code directly.

#### Galileo

| RINEX 2 Code | RINEX 3 Equivalent | Resolved `signal` | Rationale                 |
| ------------ | ------------------ | ----------------- | ------------------------- |
| `x1`         | `x1C`              | `1C`              | E1 OS (Open Service).     |
| `x5`         | `x5Q`              | `5Q`              | E5a Q-channel (pilot).    |
| `x7`         | `x7Q`              | `7Q`              | E5b Q-channel (pilot).    |
| `x8`         | `x8Q`              | `8Q`              | E5(a+b) AltBOC Q-channel. |
| `x6`         | `x6C`              | `6C`              | E6 PRS.                   |

#### SBAS

| RINEX 2 Code | RINEX 3 Equivalent | Resolved `signal` | Rationale            |
| ------------ | ------------------ | ----------------- | -------------------- |
| `x1`         | `x1C`              | `1C`              | L1 C/A.              |
| `x5`         | `x5I`              | `5I`              | L5 I-channel (data). |

### A.3 Limitations & Caveats

- **The mapping is assumption-based.** RINEX 2.11 is inherently ambiguous for the tracking attribute. The defaults above reflect the most common geodetic receiver configurations, but individual files may contain observations from a different tracking mode than assumed.
- **No `_` or `U` sentinel values.** Rather than storing an "unknown" marker (e.g., `1_` or `1U`), the schema always resolves to a concrete signal code at ingestion time. This avoids propagating ambiguity into downstream analysis, at the cost of being potentially wrong for edge-case files.
- **RINEX 2 codes not listed in these tables are dropped** during ingestion, as no safe default mapping exists for them.
