# ADR 002: Size

How much storage and bandwidth the measurements take as `float64` and as decimals at scale 3 and scale 4, measured for [ADR 002](./index.md). See [Method](./method.md) for the sources and encodings.

## What is measured

Every figure is **bytes per observation**: the encoded size divided by the number of observations (one row: one signal from one satellite at one epoch). This makes sources of different sizes comparable.

Three representations of the same rows are compared:

- **`float64`**: the measurements as a floating-point decoder produces them.
- **Scale 3** and **scale 4**: the same measurements quantized at decode to three or four fractional digits, stored as decimals (scaled integers).

Each is written in three formats: Parquet (archives and lakehouse tables), Arrow IPC (in-memory exchange and Arrow Flight), and Protobuf (real-time streams). Every file and message was read back and compared value by value; all were lossless, so the sizes below compare representations of identical information at each scale.

Parquet and Arrow IPC rows are grouped by signal within 5-minute bins: ordered by stream, 5-minute bin, constellation, satellite, signal, then epoch, so each signal's values are consecutive in time. [Row order](#row-order) compares this with an epoch-major order. Protobuf carries one message per epoch, so row order does not apply to it.

## Key findings

- **Decimals are smaller than `float64` in every format, for every source but one.** In Parquet, with each representation's best encoding, scale 4 is 27–45% smaller than `float64` for real-time streams and 24–36% for RINEX. In Arrow IPC it is 32–58% smaller, and in compressed Protobuf 4–20% smaller.
- **Grouping each signal's values in time favours decimals.** Against the epoch-major order, it shrinks `float64` by 5–12% and scale 4 by 13–23%, which widens the Parquet saving from 16–35% to 24–45%.
- **The one exception is a format whose measurements are short binary fractions.** Its `float64` values have long runs of zero bits, which compress very well; there scale 4 is 5% larger than `float64` in Parquet and 14% larger in Protobuf. In Arrow, which has no byte-stream split, scale 4 is still 3% smaller.
- **Scale 4 costs 15–17% over scale 3** for real-time streams and 8–9% for RINEX, in whole Parquet files.
- **The encoding matters, most for `float64`.** `BYTE_STREAM_SPLIT` shrinks `float64` by 11–32%; the best encoding shrinks decimals by 8–18%. For decimals the best is `DELTA_BINARY_PACKED` for most 1 Hz streams and `BYTE_STREAM_SPLIT` for 15 s RINEX. Comparing decimals with `float64` without `BYTE_STREAM_SPLIT` would overstate the savings.
- **Delta coding of the integers is the biggest lever for streams.** Differencing each signal against the previous epoch shrinks a compressed Protobuf stream by 38–50%; differencing within the epoch as well brings it to 7.7–9.5 bytes per observation at scale 4, against 14–27 for `float64` messages.

```{figure} figures/size-parquet.svg
:name: fig-adr002-size-parquet
:alt: Horizontal bars per source for float64, scale 3 and scale 4, each with its best Parquet encoding. Scale 4 is 24 to 45 percent smaller than float64 for every source except format P, where it is 5 percent larger.
:width: 100%

Bytes per observation for the four measurement columns in Parquet with zstd, each representation with its best encoding. Thin ticks mark `float64` with `PLAIN` encoding; the right-hand column compares scale 4 with `float64`.
```

## Parquet: measurement columns by encoding

The four measurement columns (`pseudorange_m`, `phase_cyc`, `doppler_hz`, `cn0_dbhz`) together, zstd-compressed. Each representation is written with each encoding Parquet offers for it:

- **PLAIN**: values written as they are.
- **BSS** (`BYTE_STREAM_SPLIT`): the first byte of every value, then the second byte of every value, and so on. Bytes that change little from row to row end up next to each other, where zstd compresses them well.
- **DELTA** (`DELTA_BINARY_PACKED`): differences between consecutive values, bit-packed. Integers only.

Bold marks each representation's smallest encoding.

| Source | `float64` PLAIN | `float64` BSS | scale 3 PLAIN | scale 3 BSS | scale 3 DELTA | scale 4 PLAIN | scale 4 BSS | scale 4 DELTA |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 22.55 | **15.66** | 9.40 | 8.45 | **7.80** | 10.56 | 9.87 | **9.00** |
| RTCM 3 MSM7 (B) | 22.52 | **15.33** | 8.67 | **7.84** | 7.88 | 9.85 | **9.10** | 9.14 |
| SBF MeasEpoch | 20.30 | **15.70** | 9.03 | 8.12 | **7.39** | 10.53 | 9.16 | **8.68** |
| SBF Meas3 | 17.35 | **12.03** | 8.93 | 7.80 | **7.48** | 10.13 | 9.38 | **8.70** |
| BINEX | 15.36 | **11.84** | 8.62 | 7.76 | **7.32** | 9.79 | 8.77 | **8.60** |
| Receiver format P | 10.63 | **8.45** | 9.02 | 7.97 | **7.64** | 10.32 | 9.50 | **8.90** |
| RINEX 2.11 | 11.35 | **8.65** | 6.58 | **5.94** | 8.07 | 7.52 | **6.53** | 8.81 |
| RINEX 3 (A) | 17.40 | **15.38** | 10.12 | **9.05** | 11.91 | 11.75 | **9.80** | 13.09 |
| RINEX 3 (B) | 17.30 | **15.31** | 10.11 | **9.12** | 11.96 | 11.68 | **9.92** | 13.18 |

- **BSS is the smallest encoding for `float64` in every source**, 11–32% below PLAIN. A double's low mantissa bytes look random in any order, so differences between consecutive doubles do not help, and Parquet offers no DELTA encoding for them.
- **For decimals, DELTA is smallest in most 1 Hz streams and BSS in 15 s RINEX.** Consecutive rows are one signal at consecutive epochs. At 1 Hz its values change little from one epoch to the next, so the differences are small integers; 15 seconds apart they change more, and BSS stays ahead. In RTCM 3 MSM7 (B) the two are within 1%.
- **Scale 4 costs 15–18% over scale 3 for the real-time streams**, each with its best encoding. RINEX carries only three fractional digits, so its fourth digit is always zero, yet scale 4 still costs 8–10%: Parquet's integer encodings with zstd do not remove a constant factor of ten.

With each representation's best encoding:

| Source | `float64` | scale 3 | scale 4 | scale 4 vs `float64` | scale 4 vs scale 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 15.66 (BSS) | 7.80 (DELTA) | 9.00 (DELTA) | −43% | +15% |
| RTCM 3 MSM7 (B) | 15.33 (BSS) | 7.84 (BSS) | 9.10 (BSS) | −41% | +16% |
| SBF MeasEpoch | 15.70 (BSS) | 7.39 (DELTA) | 8.68 (DELTA) | −45% | +17% |
| SBF Meas3 | 12.03 (BSS) | 7.48 (DELTA) | 8.70 (DELTA) | −28% | +16% |
| BINEX | 11.84 (BSS) | 7.32 (DELTA) | 8.60 (DELTA) | −27% | +17% |
| Receiver format P | 8.45 (BSS) | 7.64 (DELTA) | 8.90 (DELTA) | +5% | +17% |
| RINEX 2.11 | 8.65 (BSS) | 5.94 (BSS) | 6.53 (BSS) | −24% | +10% |
| RINEX 3 (A) | 15.38 (BSS) | 9.05 (BSS) | 9.80 (BSS) | −36% | +8% |
| RINEX 3 (B) | 15.31 (BSS) | 9.12 (BSS) | 9.92 (BSS) | −35% | +9% |

## Row order

An epoch-major order sorts by stream, epoch, constellation, satellite, signal, so consecutive rows are different signals of one epoch. Grouping each signal's values in time, within 5-minute bins, puts values that differ little next to each other. Each representation with its best encoding, four measurement columns:

| Source | Epoch-major `float64` | Epoch-major scale 4 | Scale 4 vs `float64` | 5-minute `float64` | 5-minute scale 4 | Scale 4 vs `float64` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 16.43 | 11.32 | −31% | 15.66 | 9.00 | −43% |
| RTCM 3 MSM7 (B) | 16.38 | 10.84 | −34% | 15.33 | 9.10 | −41% |
| SBF MeasEpoch | 16.97 | 10.96 | −35% | 15.70 | 8.68 | −45% |
| SBF Meas3 | 13.32 | 11.21 | −16% | 12.03 | 8.70 | −28% |
| BINEX | 12.94 | 10.43 | −19% | 11.84 | 8.60 | −27% |
| Receiver format P | 9.61 | 10.93 | +14% | 8.45 | 8.90 | +5% |
| RINEX 2.11 | 9.70 | 7.51 | −23% | 8.65 | 6.53 | −24% |
| RINEX 3 (A) | 16.49 | 11.40 | −31% | 15.38 | 9.80 | −36% |
| RINEX 3 (B) | 16.48 | 11.44 | −31% | 15.31 | 9.92 | −35% |

- **Every representation gets smaller, decimals the most.** `float64` shrinks by 5–12%, scale 4 by 13–23%. Grouping helps an integer twice: its differences become small (DELTA) and its high bytes become constant (BSS). A double gains only in its sign, exponent and leading mantissa bytes.
- **The gain is largest for 1 Hz streams** (16–23% for scale 4) and smallest for 15 s RINEX (13–14%), whose values change more between consecutive rows.
- **The row order is not part of this decision.** Coarser bins (an hour) compress further and finer bins (a minute) less; the bin also decides how many rows a time-range query reads.

## Parquet: per measurement column

The same files, split by column, each representation with its best encoding.

```{figure} figures/size-columns.svg
:name: fig-adr002-size-columns
:alt: Small multiples, one panel per measurement column, with bars per source for float64, scale 3 and scale 4. Decimals are smaller for code, phase and most Doppler columns; float64 is smaller for most snr columns.
:width: 100%

Bytes per observation per measurement column, Parquet with zstd, each representation with its best encoding.
```

In the table, each cell gives `float64` / scale 3 / scale 4.

| Source | `pseudorange_m` | `phase_cyc` | `doppler_hz` | `cn0_dbhz` |
| --- | --- | --- | --- | --- |
| RTCM 3 MSM7 (A) | 4.74 / 2.26 / 2.68 | 5.05 / 2.66 / 3.07 | 5.22 / 1.57 / 1.94 | 0.64 / 1.31 / 1.30 |
| RTCM 3 MSM7 (B) | 4.49 / 2.28 / 2.65 | 4.82 / 2.82 / 3.20 | 5.51 / 1.77 / 1.99 | 0.51 / 0.96 / 1.27 |
| SBF MeasEpoch | 4.33 / 2.24 / 2.66 | 4.86 / 2.62 / 3.03 | 6.14 / 2.00 / 2.42 | 0.38 / 0.54 / 0.58 |
| SBF Meas3 | 4.54 / 2.19 / 2.61 | 4.70 / 2.52 / 2.92 | 2.19 / 1.55 / 1.97 | 0.61 / 1.23 / 1.21 |
| BINEX | 4.20 / 2.18 / 2.60 | 4.75 / 2.62 / 3.04 | 1.71 / 1.68 / 2.09 | 1.19 / 0.84 / 0.86 |
| Receiver format P | 2.12 / 2.23 / 2.65 | 3.54 / 2.66 / 3.08 | 1.38 / 1.56 / 1.98 | 1.41 / 1.19 / 1.19 |
| RINEX 2.11 | 4.38 / 2.52 / 2.75 | 3.82 / 2.55 / 2.86 | 0.00 / 0.00 / 0.00 | 0.44 / 0.88 / 0.93 |
| RINEX 3 (A) | 4.34 / 2.50 / 2.79 | 4.98 / 3.34 / 3.66 | 5.51 / 2.12 / 2.20 | 0.56 / 1.09 / 1.15 |
| RINEX 3 (B) | 4.28 / 2.47 / 2.72 | 4.93 / 3.28 / 3.64 | 5.47 / 2.10 / 2.23 | 0.64 / 1.28 / 1.34 |

- **`pseudorange_m` and `phase_cyc` carry most of the bytes.** At scale 4, decimals save 36–43% on `pseudorange_m` and 25–39% on `phase_cyc` (format P aside). The fourth digit adds 0.2–0.4 bytes to each.
- **`doppler_hz` depends on how the source encodes it.** Where it arrives as a short binary fraction or a single-precision value (SBF Meas3, BINEX, format P), `float64` is about as small as the decimal, or smaller. Elsewhere the decimal is 2.5–3 times smaller. RINEX 2.11 shows zero because the file carries no Doppler.
- **`cn0_dbhz` is the one column where `float64` is usually smaller.** C/N₀ comes in coarse steps such as 0.25 or 1/16 dB-Hz, which are short binary fractions: as doubles they are mostly zero bytes, which BSS and zstd remove. The decimal multiplies them by 10⁴, which spreads them across the integer's low bytes. BINEX and format P are the exceptions. The column is small either way (0.4–1.4 bytes).

## Parquet: whole file

All columns of the observation schema, measurement columns in each representation's best encoding. The other columns are identical in every file.

| Source | `float64` | scale 3 | scale 4 | scale 4 vs `float64` | scale 4 vs scale 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 16.04 | 8.18 | 9.38 | −42% | +15% |
| RTCM 3 MSM7 (B) | 15.57 | 8.08 | 9.34 | −40% | +16% |
| SBF MeasEpoch | 16.28 | 7.97 | 9.26 | −43% | +16% |
| SBF Meas3 | 12.33 | 7.78 | 9.01 | −27% | +16% |
| BINEX | 11.99 | 7.47 | 8.75 | −27% | +17% |
| Receiver format P | 8.68 | 7.86 | 9.13 | +5% | +16% |
| RINEX 2.11 | 9.02 | 6.31 | 6.91 | −23% | +9% |
| RINEX 3 (A) | 15.64 | 9.32 | 10.07 | −36% | +8% |
| RINEX 3 (B) | 15.62 | 9.43 | 10.23 | −34% | +9% |

The measurement columns are almost the whole file: all other columns together take 0.15–0.6 bytes per observation. Savings on the measurements therefore carry over to the file nearly unchanged.

## Arrow IPC

The four measurement columns in Arrow's IPC format (the format of Arrow Flight and of Arrow files), with zstd-compressed buffers. The last column gives the uncompressed size.

| Source | `float64` | scale 3 | scale 4 | scale 4 vs `float64` | uncompressed `float64` / decimal |
| --- | ---: | ---: | ---: | ---: | --- |
| RTCM 3 MSM7 (A) | 23.76 | 9.41 | 10.56 | −56% | 32.25 / 28.25 |
| RTCM 3 MSM7 (B) | 23.64 | 8.70 | 9.86 | −58% | 32.25 / 28.25 |
| SBF MeasEpoch | 20.48 | 9.05 | 10.52 | −49% | 32.13 / 28.13 |
| SBF Meas3 | 17.21 | 8.92 | 10.11 | −41% | 32.25 / 28.25 |
| BINEX | 15.87 | 8.67 | 9.83 | −38% | 32.25 / 28.25 |
| Receiver format P | 10.67 | 9.03 | 10.34 | −3% | 32.00 / 28.00 |
| RINEX 2.11 | 11.48 | 6.70 | 7.65 | −33% | 32.50 / 28.50 |
| RINEX 3 (A) | 17.42 | 10.13 | 11.76 | −32% | 32.25 / 28.25 |
| RINEX 3 (B) | 17.32 | 10.14 | 11.72 | −32% | 32.25 / 28.25 |

- **Uncompressed, the sizes are fixed by the types**: four `float64` columns take 32 bytes per observation, three `decimal64` columns and one `decimal32` take 28. The rest is the validity bitmaps.
- **Compressed, decimals are about half the size of `float64` for real-time streams.** Arrow IPC compresses each buffer as a whole and has no equivalent of BSS, so the random-looking low bytes of a double compress poorly. The exception is again format P.

## Protobuf, zstd

One message per epoch, as a real-time stream would carry it, zstd-compressed in batches of 64 messages, as a Kafka producer would batch them. Sizes are whole messages, including time, satellite and signal identifiers and flags; the `float64` and scaled-integer messages differ only in the four measurement fields. s3 and s4 are scales 3 and 4.

The delta codings replace each scaled integer with a difference:

- **Intra-epoch**: each signal minus the satellite's first signal for the same measurement. Signals of one satellite share most of their range.
- **Inter-epoch**: each value minus the same signal's value in the previous epoch, restarted at a keyframe every K epochs so that a consumer can join the stream (K = 60).
- **Both**: inter-epoch differences, further differenced within the epoch (K = 5 and K = 60).

```{figure} figures/size-protobuf.svg
:name: fig-adr002-size-protobuf
:alt: Dot plot per source: float64 messages in orange and scale-4 messages in blue for plain, intra-epoch, inter-epoch and both delta codings. Each delta coding is smaller than the last; both together reach 5 to 10 bytes per observation against 14 to 27 for float64.
:width: 100%

Bytes per observation for a real-time Protobuf stream at scale 4, zstd in batches of 64 messages, by delta coding (keyframe every 60 epochs), against `float64` messages.
```

| Source | `float64` | Plain s3 | Plain s4 | Intra-epoch s3 | Intra-epoch s4 | Inter-epoch s3 | Inter-epoch s4 | Both, K=5 s3 | Both, K=5 s4 | Both, K=60 s3 | Both, K=60 s4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 25.05 | 19.41 | 21.30 | 15.98 | 16.18 | 9.76 | 10.68 | 10.48 | 10.98 | 8.73 | 9.53 |
| RTCM 3 MSM7 (B) | 26.55 | 18.97 | 21.16 | 14.36 | 15.01 | 9.33 | 10.42 | 8.86 | 9.63 | 7.44 | 8.34 |
| SBF MeasEpoch | 22.26 | 15.92 | 18.26 | 14.02 | 14.93 | 9.31 | 10.40 | 9.13 | 10.11 | 7.85 | 8.51 |
| SBF Meas3 | 17.11 | 14.35 | 16.44 | 14.01 | 14.72 | 9.15 | 10.20 | 8.71 | 9.50 | 7.54 | 8.41 |
| BINEX | 21.52 | 17.63 | 19.68 | 12.57 | 13.38 | 8.84 | 10.07 | 7.90 | 8.86 | 6.81 | 7.72 |
| Receiver format P | 14.38 | 14.41 | 16.35 | 12.71 | 14.13 | 8.64 | 10.00 | 7.99 | 9.35 | 6.96 | 8.33 |
| RINEX 2.11 | 13.96 | 10.04 | 11.10 | 7.92 | 7.92 | 6.98 | 6.98 | 5.88 | 5.88 | 5.41 | 5.41 |
| RINEX 3 (A) | 21.57 | 15.78 | 17.23 | 12.27 | 12.27 | 10.53 | 10.53 | 8.63 | 8.63 | 7.87 | 7.87 |
| RINEX 3 (B) | 21.41 | 16.07 | 17.65 | 12.32 | 12.32 | 10.62 | 10.63 | 8.83 | 8.83 | 8.09 | 8.09 |

- **Plain scaled integers are 4–20% smaller than `float64`** (larger for format P), less than in Parquet: Protobuf has no byte-stream split, and zstd over interleaved messages finds less structure.
- **Inter-epoch differencing cuts the stream by 38–50%.** A signal's measurements change smoothly from one epoch to the next, so their differences are small integers.
- **Both codings together are smallest**: 7.7–9.5 bytes per observation at scale 4 for real-time streams, 5.4–8.1 for RINEX, against 14–27 for `float64`. A longer keyframe interval (60 rather than 5 epochs) saves a further 8–16%.
- **The delta codings divide each column by its greatest common divisor**, so RINEX, whose fourth digit is always zero, costs exactly the same at both scales. For real-time streams scale 4 adds 8–20%.

## Protobuf, uncompressed

The same messages before compression, for links where compression is not applied.

| Source | `float64` | Plain s3 | Plain s4 | Intra-epoch s3 | Intra-epoch s4 | Inter-epoch s3 | Inter-epoch s4 | Both, K=5 s3 | Both, K=5 s4 | Both, K=60 s3 | Both, K=60 s4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 53.31 | 40.48 | 40.69 | 26.87 | 27.62 | 12.05 | 13.02 | 13.88 | 14.77 | 10.91 | 11.83 |
| RTCM 3 MSM7 (B) | 52.25 | 39.15 | 39.41 | 24.18 | 24.83 | 11.98 | 12.90 | 12.60 | 13.38 | 9.95 | 10.76 |
| SBF MeasEpoch | 52.86 | 39.56 | 39.84 | 24.32 | 25.18 | 13.22 | 14.21 | 13.97 | 15.03 | 11.58 | 12.69 |
| SBF Meas3 | 52.40 | 39.14 | 39.38 | 25.08 | 25.69 | 15.32 | 16.14 | 15.61 | 16.39 | 13.45 | 14.27 |
| BINEX | 43.57 | 30.21 | 30.49 | 19.23 | 20.04 | 10.42 | 10.99 | 10.32 | 11.18 | 8.28 | 9.15 |
| Receiver format P | 43.82 | 30.44 | 30.71 | 20.31 | 21.75 | 10.85 | 12.13 | 10.93 | 12.35 | 8.78 | 10.20 |
| RINEX 2.11 | 30.96 | 23.90 | 23.90 | 15.61 | 15.61 | 10.70 | 10.70 | 10.24 | 10.24 | 9.01 | 9.01 |
| RINEX 3 (A) | 44.75 | 31.68 | 31.93 | 20.67 | 20.67 | 15.52 | 15.52 | 14.75 | 14.75 | 13.39 | 13.39 |
| RINEX 3 (B) | 44.53 | 31.55 | 31.81 | 20.28 | 20.28 | 15.02 | 15.02 | 14.37 | 14.37 | 13.00 | 13.00 |

Scaled integers are written as variable-length integers, which saves 23–30% against fixed eight-byte doubles. The extra digit of scale 4 rarely needs another byte, so scales 3 and 4 differ by less than 1% uncompressed; the difference appears after compression, where the extra digit adds entropy.
