# GNSS Observations Schema Specification

**Version:** 1.0.0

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

- **Raw Observations:** The complete scientific payload (pseudorange, carrier phase, Doppler, SNR) with all receiver-reported health flags, stored in a long columnar format at the individual epoch-satellite-signal grain.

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

| Field          | Type            | Required | Description                                                                                                                                        |
| -------------- | --------------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `epoch`        | `timestamp(us)` | **Yes**  | The base timestamp in GPS Time (microsecond precision aligned with Iceberg/Arrow, e.g., `2026-02-24 00:00:00.000000`).                             |
| `epoch_ns_ps`  | `uint32`        | **Yes**  | Fractional microsecond in picoseconds (range: `0–999,999`). Ensures lossless compatibility with the picosecond precision introduced in RINEX 4.02. |
| `clock_offset` | `float64`       | No       | Receiver clock offset in seconds, if calculated/provided by the receiver.                                                                          |

### 4.3 Observation Dimensions

These fields define the specific target and signal of the measurement.

| Field           | Type     | Required | Description                                                                                                                                                                                                                                                 |
| --------------- | -------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `constellation` | `string` | **Yes**  | Single-character RINEX system identifier (`G`, `R`, `E`, `C`, `I`, `J`, `S`). Retained as an explicit column for efficient top-level filtering, partitioning, and forward compatibility with future systems whose SVIDs may not embed the system character. |
| `satellite`     | `string` | **Yes**  | RINEX Space Vehicle Identifier (e.g., `G01`, `R09`, `S20`). See [The `satellite` SVID](#the-satellite-svid) below.                                                                                                                                          |
| `signal`        | `string` | **Yes**  | 2-character signal code derived from the RINEX 3/4 observation code (e.g., `1C`, `2W`, `5Q`). See [The `signal` Code](#the-signal-code) below.                                                                                                              |
| `fcn`           | `int8`   | No       | GLONASS Frequency Channel Number (typically -7 to +24). Required for converting GLONASS FDMA phase cycles to distance. Null for CDMA signals.                                                                                                               |

#### The `satellite` SVID

The `satellite` column carries the RINEX **Space Vehicle Identifier (SVID)** — the same string identifier used by IGS exchange products (SP3 orbits, clock files, ANTEX, bias products). The schema treats the SVID as an opaque label and defers its shape to the RINEX specification.

Under RINEX 4.02, the SVID is a 3-character string composed of a system character followed by a zero-padded two-digit identifier within that system (e.g., `G01`, `R09`, `S20`). The numeric portion follows the RINEX convention per constellation:

| Constellation | System char | Numeric portion         | Example                     |
| ------------- | ----------- | ----------------------- | --------------------------- |
| GPS           | `G`         | PRN                     | `G01` ⇒ PRN 1               |
| GLONASS       | `R`         | Slot Number             | `R09` ⇒ Slot 9              |
| Galileo       | `E`         | PRN                     | `E02` ⇒ PRN 2               |
| BeiDou        | `C`         | PRN                     | `C21` ⇒ PRN 21              |
| QZSS          | `J`         | PRN within block (1–10) | `J03` ⇒ PRN 195 (broadcast) |
| NavIC / IRNSS | `I`         | PRN                     | `I04` ⇒ PRN 4               |
| SBAS          | `S`         | Broadcast PRN − 100     | `S20` ⇒ PRN 120             |

> [!NOTE]
> Future GNSS systems and future revisions of RINEX may define SVIDs that do not match the current `[A-Z][0-9]{2}` shape or do not embed the system character. This schema adopts whatever form RINEX specifies; the explicit `constellation` column ensures top-level system identification & filtering without parsing the SVID.

#### The `signal` Code

RINEX 3/4 identifies every observation with a three-character code composed of three positional components:

| Position | Name          | Description                                                                                          | Examples           |
| -------- | ------------- | ---------------------------------------------------------------------------------------------------- | ------------------ |
| 1st      | **Type**      | The observable type: pseudorange (`C`), carrier phase (`L`), Doppler (`D`), or SNR (`S`).            | `C`, `L`, `D`, `S` |
| 2nd      | **Band**      | The frequency band digit, constellation-dependent (e.g., `1` = L1/G1/E1, `2` = L2/G2, `5` = L5/E5a). | `1`, `2`, `5`, `7` |
| 3rd      | **Attribute** | The tracking mode or channel (e.g., `C` = C/A, `W` = Z-tracking, `Q` = pilot, `L` = L2C long code).  | `C`, `W`, `P`, `Q` |

For example, `C1W` is a pseudorange (`C`) on band 1 (`1`) using Z-tracking (`W`).

This schema's long columnar structure already separates the observable type into dedicated columns (`code`, `phase`, `doppler`, `snr`), so the first character is redundant. The `signal` field therefore stores only the **band + attribute** pair — the second and third characters — as a 2-character code (e.g., `1W`, `2W`, `5Q`).

> _Refer to **§5.2.17 Observation Codes** in the [RINEX 4.02 format specification](https://files.igs.org/pub/data/format/rinex_4.02.pdf) for more detail on the three-character code._

> _Legacy RINEX 2.11 codes lack the attribute character and must be resolved to a concrete `signal` value, see [Appendix A](#appendix-a-rinex-211-signal-code-mapping)._

### 4.4 The Measurements (Observables)

The core scientific payload. Nulls are explicitly permitted, as a receiver may track Code without successfully locking onto Carrier Phase.

| Field     | Type      | Required | Description                                                                                |
| --------- | --------- | -------- | ------------------------------------------------------------------------------------------ |
| `phase`   | `float64` | No       | Carrier phase observation (Cycles).                                                        |
| `code`    | `float64` | No       | Pseudorange observation (Meters).                                                          |
| `doppler` | `float64` | No       | Doppler observation (Hz).                                                                  |
| `snr`     | `float64` | No       | Raw signal-to-noise ratio / Carrier-to-noise density ($C/N_0$ in dB-Hz).                   |
| `ssi`     | `uint8`   | No       | Legacy Signal Strength Indicator. A qualitative integer (1-9) preserved from legacy RINEX. |

### 4.5 Health Flags & Indicators

Legacy bit-packed integer flags and encoded streams are explicitly decoded into native, physically meaningful columns. This allows for rapid SQL filtering without requiring researchers to implement complex RTCM/RINEX decoding tables in their queries, while enumerations are preserved natively.

| Field                  | Type      | Required | Description                                                                                                                                                                                                                                             |
| ---------------------- | --------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `loss_of_lock`         | `bool`    | **Yes**  | Explicit Loss of Lock Indicator. Unpacked from RINEX LLI (Bit 0) or inferred from RTCM `lock_time_indicator` resets.                                                                                                                                    |
| `half_cycle_ambiguity` | `bool`    | **Yes**  | Half-cycle ambiguity indicator. Unpacked from RINEX LLI (Bit 1), RTCM DF420, or SBF ObsInfo (Bit 2).                                                                                                                                                    |
| `boc_tracking`         | `bool`    | **Yes**  | Indicates BOC-tracking of an MBOC-modulated signal (which may suffer from increased noise). Unpacked from RINEX LLI (Bit 2).                                                                                                                            |
| `lock_time`            | `float64` | No       | Continuous tracking lock time in seconds. Decoded from the raw RTCM `lock_time_indicator` (DF402) so the data is physically meaningful at query time. _(Must be re-encoded according to RTCM range mappings if streaming back to legacy RTCM formats)._ |
| `epoch_flag`           | `uint8`   | No       | Epoch event flag as defined in the RINEX specification enumeration (e.g., 0 = OK, 1 = Power Failure, 2 = Start Moving Antenna, 3 = New Site Occupation, 5 = External Event).                                                                            |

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

| RINEX 2 Code | Resolved `signal` | RINEX 3 Equivalent | Rationale                                         |
| ------------ | ----------------- | ------------------ | ------------------------------------------------- |
| `C1`         | `1C`              | `x1C`              | C/A code on L1.                                   |
| `P1`         | `1W`              | `x1W`              | P(Y)-code / Z-tracking on L1 under Anti-Spoofing. |
| `C2`         | `2L`              | `x2L`              | L2C civil long code.                              |
| `P2`         | `2W`              | `x2W`              | P(Y)-code / Z-tracking on L2 under Anti-Spoofing. |
| `x5`         | `5Q`              | `x5Q`              | L5 Q-channel (pilot).                             |
| `x1` (L,D,S) | `1C`              | `x1C`              | Phase/Doppler/SNR assumed C/A on L1.              |
| `x2` (L,D,S) | `2W`              | `x2W`              | Phase/Doppler/SNR assumed Z-tracking on L2.       |

> **Key decision:** GPS `P1`/`P2` map to the `W` (Z-tracking) attribute, not `P`, because the vast majority of legacy GPS RINEX 2 files were produced by geodetic receivers operating under Anti-Spoofing, where the receiver reconstructs the P-code via codeless or semicodeless techniques — which RINEX 3 designates as `W`.

#### GLONASS

| RINEX 2 Code | Resolved `signal` | RINEX 3 Equivalent | Rationale                            |
| ------------ | ----------------- | ------------------ | ------------------------------------ |
| `C1`         | `1C`              | `x1C`              | Standard-accuracy C/A code on G1.    |
| `P1`         | `1P`              | `x1P`              | High-accuracy P-code on G1.          |
| `C2`         | `2C`              | `x2C`              | C/A code on G2.                      |
| `P2`         | `2P`              | `x2P`              | High-accuracy P-code on G2.          |
| `x1` (L,D,S) | `1C`              | `x1C`              | Phase/Doppler/SNR assumed C/A on G1. |
| `x2` (L,D,S) | `2C`              | `x2C`              | Phase/Doppler/SNR assumed C/A on G2. |

> **Key decision:** GLONASS `P1`/`P2` map to the `P` attribute (not `W`), because GLONASS does not employ Anti-Spoofing and receivers track the P-code directly.

#### Galileo

| RINEX 2 Code | Resolved `signal` | RINEX 3 Equivalent | Rationale                 |
| ------------ | ----------------- | ------------------ | ------------------------- |
| `x1`         | `1C`              | `x1C`              | E1 OS (Open Service).     |
| `x5`         | `5Q`              | `x5Q`              | E5a Q-channel (pilot).    |
| `x7`         | `7Q`              | `x7Q`              | E5b Q-channel (pilot).    |
| `x8`         | `8Q`              | `x8Q`              | E5(a+b) AltBOC Q-channel. |
| `x6`         | `6C`              | `x6C`              | E6 PRS.                   |

#### SBAS

| RINEX 2 Code | Resolved `signal` | RINEX 3 Equivalent | Rationale            |
| ------------ | ----------------- | ------------------ | -------------------- |
| `x1`         | `1C`              | `x1C`              | L1 C/A.              |
| `x5`         | `5I`              | `x5I`              | L5 I-channel (data). |

### A.3 Limitations & Caveats

- **The mapping is assumption-based.** RINEX 2.11 is inherently ambiguous for the tracking attribute. The defaults above reflect the most common geodetic receiver configurations, but individual files may contain observations from a different tracking mode than assumed.
- **No `_` or `U` sentinel values.** Rather than storing an "unknown" marker (e.g., `1_` or `1U`), the schema always resolves to a concrete signal code at ingestion time. This avoids propagating ambiguity into downstream analysis, at the cost of being potentially wrong for edge-case files.
- **RINEX 2 codes not listed in these tables are dropped** during ingestion, as no safe default mapping exists for them.
