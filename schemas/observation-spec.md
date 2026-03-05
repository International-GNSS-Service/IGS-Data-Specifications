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

| Field          | Type             | Required | Description                                                                                                                       |
| -------------- | ---------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `epoch`        | `timestamp(ns)`  | **Yes**  | The base timestamp in GPS Time (nanosecond precision natively supported by Iceberg/Arrow, e.g., `2026-02-24 00:00:00.000000000`). |
| `epoch_pico`   | `uint16`         | **Yes**  | Picosecond remainder (range: `0–999`). Ensures lossless compatibility with the sub-nanosecond precision introduced in RINEX 4.02. |
| `clock_offset` | `float64`        | No       | Receiver clock offset in seconds, if calculated/provided by the receiver.                                                         |

### 4.3 Observation Dimensions

These fields define the specific target and signal of the measurement.

| Field           | Type     | Required | Description                                                                                                   |
| --------------- | -------- | -------- | ------------------------------------------------------------------------------------------------------------- |
| `constellation` | `string` | **Yes**  | Single-character GNSS constellation identifier (`G`, `R`, `E`, `C`, `I`, `J`, `S`).                           |
| `satellite`     | `uint16` | **Yes**  | PRN or Slot Number. _(G, E, C, I, J = PRN; R = Slot Number; S = PRN - 100)_.                                  |
| `signal`        | `string` | **Yes**  | The standard 2-character RINEX 3/4 observation code defining the band and attribute (e.g., `1C`, `2W`, `5Q`). |

### 4.4 The Measurements (Observables)

The core scientific payload. Nulls are explicitly permitted, as a receiver may track Code without successfully locking onto Carrier Phase.

| Field     | Type      | Required | Description                                                              |
| --------- | --------- | -------- | ------------------------------------------------------------------------ |
| `phase`   | `float64` | No       | Carrier phase observation (Cycles).                                      |
| `code`    | `float64` | No       | Pseudorange observation (Meters).                                        |
| `doppler` | `float64` | No       | Doppler observation (Hz).                                                |
| `snr`     | `float64` | No       | Raw signal-to-noise ratio / Carrier-to-noise density ($C/N_0$ in dB-Hz). |

### 4.5 Health Flags & Indicators

Legacy bit-packed integer flags and encoded streams are explicitly decoded into native, physically meaningful columns. This allows for rapid SQL filtering without requiring researchers to implement complex RTCM/RINEX decoding tables in their queries, while enumerations are preserved natively.

| Field                  | Type      | Required | Description                                                                                                                                                                                                                                             |
| ---------------------- | --------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `loss_of_lock`         | `bool`    | **Yes**  | Explicit Loss of Lock Indicator. Unpacked from RINEX LLI (Bit 0) or inferred from RTCM `lock_time_indicator` resets.                                                                                                                                    |
| `half_cycle_ambiguity` | `bool`    | **Yes**  | Half-cycle ambiguity indicator. Unpacked from RINEX LLI (Bit 1), RTCM DF420, or SBF ObsInfo (Bit 2).                                                                                                                                                    |
| `boc_tracking`         | `bool`    | **Yes**  | Indicates BOC-tracking of an MBOC-modulated signal (which may suffer from increased noise). Unpacked from RINEX LLI (Bit 2).                                                                                                                            |
| `lock_time`            | `float64` | No       | Continuous tracking lock time in seconds. Decoded from the raw RTCM `lock_time_indicator` (DF402) so the data is physically meaningful at query time. _(Must be re-encoded according to RTCM range mappings if streaming back to legacy RTCM formats)._ |
| `epoch_flag`           | `uint8`   | No       | Epoch event flag as defined in the RINEX specification enumeration (e.g., 0 = OK, 1 = Power Failure, 2 = Start Moving Antenna, 3 = New Site Occupation, 5 = External Event).                                                                            |
