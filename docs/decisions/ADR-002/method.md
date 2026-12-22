# ADR 002: Method

How the evidence for [ADR 002](./index.md) was gathered. Results are in [Size](./size.md) and [Reproducibility](./reproducibility.md).

## Sources

| Source            | Sample              | Epochs  | Observations |
| ----------------- | ------------------- | ------: | -----------: |
| RTCM 3 MSM7 (A)   | 30 streams, 1 h     | 107,990 |    7,631,429 |
| RTCM 3 MSM7 (B)   | 40 streams, 10 min  |  24,000 |    4,037,392 |
| SBF MeasEpoch     | 1 stream, 1 h       |   3,600 |      489,152 |
| SBF Meas3         | 2 streams, 1 h      |   7,194 |    1,134,606 |
| BINEX             | 40 streams, 1 h     | 143,939 |   27,667,341 |
| Receiver format P | 2 streams, 1 h      |   5,872 |      904,656 |
| RINEX 2.11        | 1 station-day, 15 s |   5,760 |      693,890 |
| RINEX 3 (A)       | 1 station-day, 15 s |   5,760 |    1,284,174 |
| RINEX 3 (B)       | 1 station-day, 15 s |   5,760 |    1,057,758 |

The streams were recorded from a real-time network's message bus, as delivered. Format P is a proprietary receiver format; its doubles are short binary fractions, which matters for its compression results. RTCM 3 MSM4 and MSM5 did not occur in the recorded traffic, and legacy RTCM 1004/1012 occurred only mixed into MSM7 streams, so neither is reported separately.

## Decoders

Each source was decoded twice:

- **Exact.** Each measurement is formed from the source's integer fields in exact rational arithmetic and rounded half to even, once, to the target scale. Doubles and decimal text are rounded from their exact value.
- **Floating point.** A conventional decoder that computes `float64` measurements, as most decoders do today. For SBF Meas3 Doppler it computes in single precision, as a widely used SBF decoder does.

Each exact decoder was checked against the format definitions in exact rational arithmetic, over random wire values across each field's full range.

## Encodings

All encodings hold the same rows. Parquet and Arrow IPC hold them grouped by signal within 5-minute bins: (station, 5-minute bin, constellation, satellite, signal, epoch). The epoch-major comparison in [Size](./size.md#row-order) uses an epoch-major order (station, epoch, constellation, satellite, signal). Each source is one Parquet file with a single row group.

- **Parquet.** zstd compression, no dictionary for the measurement columns. Decimals stored as integers (`INT64`, or `INT32` for precision ≤ 9). The measurement columns were written with each of `PLAIN`, `BYTE_STREAM_SPLIT` (BSS) and, for decimals, `DELTA_BINARY_PACKED`.
- **Arrow IPC.** `decimal64` (`decimal32` for `cn0_dbhz`) or `float64`, zstd-compressed buffers.
- **Protobuf.** One message per epoch, zstd over batches of 64 messages in arrival order. `float64` measurements, scaled `sint64` measurements, and four delta codings of the scaled integers:
  - **Intra-epoch:** each signal minus the satellite's first signal for the same measurement.
  - **Inter-epoch:** each value minus the same signal's value in the previous epoch, restarted at a keyframe every K epochs (K = 60).
  - **Both:** inter-epoch differences, further differenced within the epoch (K = 5 and K = 60).

  The delta codings divide each column by its greatest common divisor, so values with fewer real digits than the scale cost nothing extra.

Sizes are bytes per observation (one row) for the four measurement columns unless stated otherwise.

## Verification

Every encoding was read back and compared with the input value by value. All were lossless at both scales.

## Reproducibility measures

For each measurement value:

- **Live ≠ replay:** the floating-point decoder's value is not identical to the decimal the archive returns.
- **Naive ≠ exact:** rounding `value × 10^S` in floating point gives a different integer from rounding the exact value.

For the velocity comparison, time-differenced carrier-phase velocity was computed for 40 BINEX streams from GPS and Galileo, using the ionosphere-free combination, Melbourne–Wübbena cycle-slip screening (threshold 0.45 cycles), elevation masks of 7° (GPS) and 5° (Galileo), the broadcast ephemerides carried in each stream, and each station's known position. Solutions were compared epoch by epoch on each axis.

## Caveats

- Real-time samples cover one hour (ten minutes for RTCM B) and at most 40 streams per source.
- Format P was measured in its compact real-time form only.
- Results for other encodings, row orders, row-group sizes or compression levels will differ. An hourly bin compresses further than a 5-minute one, a one-minute bin less.
