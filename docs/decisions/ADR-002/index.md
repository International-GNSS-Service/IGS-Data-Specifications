# ADR 002: Fixed-Point Decimal Observables, Quantized at Decode

- **Date:** 2026-12-05
- **Status:** Proposed
- **Domain:** GNSS Observation Storage & Reproducibility

## 1. Context

The [observation schema](../../schemas/observations/v1/observation-spec.md) has to choose a type for the four measurements (`pseudorange_m`, `phase_cyc`, `doppler_hz`, `cn0_dbhz`). Most GNSS software decodes them to `float64`, so storing that double is the obvious choice.

Three problems follow from storing doubles:

- **Most sources do not carry doubles.** RTCM, SBF, BINEX and most receiver binary formats transmit integers with a fixed resolution; RINEX transmits decimal text with three fractional digits. Only a few receiver logs carry IEEE doubles. Otherwise a double is an artefact of the decoder, and its last bits depend on the order of operations each decoder happens to use. Two correct decoders of the same bytes produce different doubles, and a double stored in a column compresses poorly because those trailing bits look random.
- **Live and archived data disagree.** A real-time consumer receives the decoder's double. A consumer replaying from an archive receives whatever the archive stored. When the archive rounds or stores a different decoder's double, every product computed live differs from the same product recomputed later.
- **Copies cannot be compared reliably.** Any two copies of the data, whether at two data centers or a data center and a user's local download, are checked for agreement with the [integrity hash](../../schemas/observations/v1/integrity-hash.md). The hash is only as consistent as its inputs, and decoding to doubles is not: the same source bytes decode to slightly different doubles in different software, and rounding them before hashing does not fully remove the difference. Two copies of the same data can then hash differently and look out of date.

## 2. Decisions

1. **Fixed-point observables.** The four measurements (`pseudorange_m`, `phase_cyc`, `doppler_hz`, `cn0_dbhz`) are decimals with four fractional digits; `lock_time_s` and `clock_offset_s` are decimals at their sources' resolution:

   | Field            | Type              | Quantum     | Range        |
   | ---------------- | ----------------- | ----------- | ------------ |
   | `pseudorange_m`  | `decimal(13, 4)`  | 0.1 mm      | ±10⁹ m       |
   | `phase_cyc`      | `decimal(15, 4)`  | 10⁻⁴ cycles | ±10¹¹ cycles |
   | `doppler_hz`     | `decimal(11, 4)`  | 0.1 mHz     | ±10⁷ Hz      |
   | `cn0_dbhz`       | `decimal(7, 4)`   | 10⁻⁴ dB-Hz  | ±10³ dB-Hz   |
   | `lock_time_s`    | `decimal(11, 3)`  | 1 ms        | 0 to 10⁸ s   |
   | `clock_offset_s` | `decimal(15, 12)` | 1 ps        | ±10³ s       |

2. **Quantize at decode, exactly.** Producers MUST compute each stored value as the source's exact value rounded half to even to the field's quantum, with no floating-point intermediate. The exact value is the rational number the source format's field definitions describe (for example RTCM MSM7 `(DF397 + DF398·2⁻¹⁰ + DF405·2⁻²⁹) · c / 1000`); for sources that carry IEEE doubles it is the exact binary value of the double, and for decimal text it is the text.
3. **One integer everywhere.** The integrity hash uses exactly the scaled integers that are stored and exchanged (the value × 10,000) for the four measurements.

## 3. Rationale

### 3.1 Why fixed-point rather than `float64`?

**Size.** A double carries more digits than the source sent. Its trailing mantissa bits are decoder rounding, they look random, and no encoding or compressor removes them. A scaled integer holds only the resolution the source carried, so it compresses to a fraction of the double:

- In Parquet with zstd, with each representation's best encoding and rows grouped by signal within 5-minute bins, whole files at scale 4 are 23–43% smaller than with `float64` measurements (16–35% for the measurement columns with rows in epoch-major order). The measurement columns are almost the whole file, so the saving applies to the archive nearly unchanged.
- In Arrow IPC the measurement columns are 32–58% smaller. In a real-time Protobuf stream, plain scaled integers are 4–20% smaller, and delta coding the integers brings the stream to 7.7–9.5 bytes per observation against 14–27 for `float64` messages.

See [Size](./size.md).

**Reproducibility.** A fixed-point value is defined by the source, not by the decoder. When every producer computes it exactly from the source's fields (section 3.3), the same bytes yield the same integer everywhere, so products computed live agree with products recomputed from an archive, and copies at different data centers hash alike. A floating-point decoder's values differ from the stored decimal for more than 99.9% of phases in every binary source measured, and a carrier-phase velocity computed live from them over 40 BINEX streams matches its archive recomputation in no epoch.

See [Reproducibility](./reproducibility.md).

### 3.2 Why four fractional digits?

RINEX, from which IGS products have been computed for decades, already stores every observation as a fixed-point decimal with three fractional digits (`F14.3`). This schema keeps that model and adds a fourth digit, because modern binary streams carry finer resolution than three digits can hold.

The quantum must be finer than the resolution of the formats the network ingests, or distinct wire values collapse into one stored value. For each field below,
- **collapses** means distinct wire values can share a stored value
- **preserved** that every wire value keeps its own stored value (rounded)
- **exact** that the stored value equals the wire value:

| Source field                       | Wire resolution                          | Scale 3 (10⁻³) | Scale 4 (10⁻⁴)                 |
| ---------------------------------- | ---------------------------------------- | -------------- | ------------------------------ |
| RTCM MSM7 fine pseudorange (DF405) | 2⁻²⁹ ms ≈ 0.56 mm                        | collapses      | preserved                      |
| RTCM MSM7 fine phase (DF406)       | 2⁻³¹ ms ≈ 0.14 mm ≈ 7·10⁻⁴ cycles (L1)   | collapses      | preserved                      |
| RTCM MSM7 fine phase rate (DF404)  | 10⁻⁴ m/s ≈ 0.5 mHz (L1)                  | collapses      | preserved                      |
| RTCM MSM7 C/N₀ (DF408)             | 2⁻⁴ dB-Hz = 0.0625                       | preserved      | exact                          |
| SBF MeasEpoch Doppler              | 10⁻⁴ Hz                                  | collapses      | exact                          |
| SBF Meas3 pseudorange              | 1 mm                                     | exact          | exact                          |
| SBF Meas3 phase                    | 10⁻³ cycles, relative to the range       | preserved      | preserved                      |
| SBF Meas3 Doppler                  | 1 mm/s ≈ 5.3 mHz (L1)                    | preserved      | preserved                      |
| SBF Meas3 C/N₀ (high resolution)   | 2⁻⁴ dB-Hz = 0.0625                       | preserved      | exact                          |
| BINEX pseudorange                  | 1 mm                                     | exact          | exact                          |
| BINEX phase (fine mode)            | 0.02 mm ≈ 1.05·10⁻⁴ cycles (L1), 0.78·10⁻⁴ (L5) | collapses | preserved on L1; collapses on L2 and L5 |
| BINEX Doppler                      | 2⁻⁸ Hz ≈ 3.9 mHz                         | preserved      | preserved                      |
| BINEX C/N₀                         | 0.1 dB-Hz                                | exact          | exact                          |

Scale 4 preserves every field listed except BINEX's fine-mode phase on L2 and L5, whose 0.02 mm step is 0.82·10⁻⁴ and 0.78·10⁻⁴ cycles at those wavelengths, slightly finer than the quantum; neighbouring wire values there can still share a stored value.

The finer grid also matters for derived products. Over 143,871 epochs from 40 real-time streams, a carrier-phase velocity computed from stored scale-4 decimals differs from the same velocity computed from full-precision doubles by 0.04 / 0.03 / 0.07 mm/s RMS (east / north / up), against 0.24 / 0.25 / 0.54 mm/s at scale 3 (see [Reproducibility](./reproducibility.md#velocity)).

### 3.3 Why quantize at decode rather than round a double?

Rounding a double is not the same as rounding the value the receiver sent. The double already carries the decoder's rounding error, and near a rounding boundary that error decides which way the value goes. Computing the rounded integer directly from the wire integers (exact rational arithmetic, which needs at most 128-bit intermediates) removes the decoder from the result: every conforming producer stores the same integer for the same bytes.

That property is what makes real-time and archived processing agree. If the real-time path hands consumers the same decimal that the archive stores, a product computed live and the same product recomputed from the archive start from identical inputs, on any day, by any data center, with any conforming decoder. Without it, a reprocessing campaign cannot distinguish a real change from decoder noise.

### 3.4 Why a decimal type rather than an integer column?

A decimal carries its scale in the schema, so query engines return metres, cycles, Hz and dB-Hz without a convention that every client must know. Parquet and Iceberg store `decimal(p, s)` with `p ≤ 18` as plain 64-bit integers (32-bit for `p ≤ 9`), so the storage is an integer column either way.

The precisions are not chosen to save storage: any precision from 10 to 18 occupies the same 64-bit integer. Section 3.5 explains how each was chosen.

### 3.5 Why these precisions?

The precisions are sized for the receivers and signals the network may ingest, including LEO-PNT and signals of opportunity up to E band (86 GHz) and receivers at cislunar distances. Values outside a column's precision MUST be written as null, so an undersized type silently drops observations; while Iceberg allows widening precision later, doing so still requires coordinating downstream schemas and cannot recover previously dropped values.

Each precision holds these bounds:

| Field | Type | Range | Largest expected value | Headroom |
| --- | --- | --- | --- | --- |
| `pseudorange_m` | `decimal(13, 4)` | ±10⁹ m | 4.5·10⁸ m: cislunar distance, Earth–Moon L2 (Earth GEO ≤ 4·10⁷ m; LEO ≤ 4·10⁶ m) | 2.2× |
| `phase_cyc` | `decimal(15, 4)` | ±10¹¹ cycles | 6.0·10¹⁰ cycles: cislunar distance at 40 GHz (LEO E band ≤ 1.2·10⁹; cislunar S band ≤ 3.7·10⁹) | 1.7× |
| `doppler_hz` | `decimal(11, 4)` | ±10⁷ Hz | 4.3·10⁶ Hz: 86 GHz at 15 km/s counter-rotating LEO (ground E band ≤ 2.2·10⁶; ground Ka band ≤ 1.0·10⁶; LEO L band ≤ 5·10⁴) | 2.3× |
| `cn0_dbhz` | `decimal(7, 4)` | ±10³ dB-Hz | Below 10² dB-Hz for any receiver (`decimal(7, 4)` and `(6, 4)` are both 32-bit) | >10× |

Cislunar distance sets `pseudorange_m` and `phase_cyc`; LEO signals at E band set `doppler_hz`. The 10⁻⁴ quantum stays well below receiver noise even at 86 GHz (0.35 µm and 0.35 µm/s).

The precisions stop short of 18 digits on purpose. Query engines such as Trino and Spark widen `decimal(p, s) ± decimal(p, s)` to `p + 1` digits and switch to 128-bit arithmetic beyond 18, so the spare digits let `phase_cyc`, `pseudorange_m` and `doppler_hz` be added or subtracted three, five and seven times (epoch, between-signal, and double differences) in 64-bit arithmetic.

## 4. Evidence

Real-time streams in RTCM 3 MSM7, SBF, BINEX and one further receiver binary format, and RINEX 2 and 3 station-days, 45 M observations in all, were each decoded twice: with exact quantization at decode, and with a conventional floating-point decoder. See [Method](./method.md).

- **Lossless.** Every encoding measured (Parquet, Arrow IPC, Protobuf) returned every value exactly, at both scales.
- **Size.** In Parquet with zstd, with rows grouped by signal within 5-minute bins, the four measurement columns at scale 4 are 24–45% smaller than `float64`, each with its best encoding (16–35% with rows in epoch-major order), and 15–18% larger than at scale 3 (8–10% for RINEX). The exception is a format whose doubles are short binary fractions, where scale 4 is 5% larger. See [Size](./size.md).
- **Reproducibility.** For every binary source, a floating-point decoder's values differ from what the archive returns for more than 99.9% of phases and 77–100% of Dopplers. Rounding the double instead of the exact value gives a different integer for 99–165 phases per million in RTCM, SBF and BINEX. A velocity product computed live and recomputed from the archive is bit-identical in 100% of epochs when both quantize at decode, and in 0% when the live side uses the decoder's doubles. See [Reproducibility](./reproducibility.md).

## 5. Consequences

- **Decoders change.** Producers form measurements from the source's integer fields with exact rational arithmetic and round once. Sources that carry doubles (some receiver logs) or decimal text (RINEX) are quantized from that exact value.
- **Real-time services SHOULD deliver the stored decimal**, not the decoder's double, so live consumers see what the archive will return.
- **The integrity hash hashes the stored integers.** Each measurement enters the hash as its scaled integer, the value × 10,000. Every stored value fits its field, so the null sentinel only ever means null.
- **No encoding is mandated.** Any standard Iceberg, Parquet or Arrow encoding of the decimal columns is acceptable. For decimals, `DELTA_BINARY_PACKED` was the smallest measured for most 1 Hz streams and `BYTE_STREAM_SPLIT` for 15 s RINEX. Some query engines cannot read `BYTE_STREAM_SPLIT` on integer columns (Athena engine v3, for one).
- **A row order that groups each signal's values in time** shrinks decimals more than `float64` (13–23% against 5–12%). It is a separate decision and is not made here.
