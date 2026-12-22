# ADR 002: Reproducibility

Reproducibility measured for [ADR 002](./index.md). See [Method](./method.md) for sources and decoders.

## Measurement values

For every measurement, the comparison asks two separate questions.

**1. Live ≠ replay.** Suppose a real-time service hands consumers the floating-point decoder's double, while the archive stores the decimal. How often do the two differ? A double computed from a binary wire value almost never lands exactly on a 10⁻³ or 10⁻⁴ grid point, so for binary sources live and replay almost always differ, by up to half a quantum.

**2. Naive ≠ exact.** Suppose instead a producer takes the double and rounds it to the grid itself, `round_half_even(value × 10^S)` in floating point. How often does it store a different integer from a producer that quantizes at decode? This is two archives disagreeing, not live against replay. It is reported in values per million.

### Summary at scale 4

```{figure} figures/repro-values.svg
:name: fig-adr002-repro-values
:alt: Heat map of sources by measurement at scale 4. Phase differs for nearly 100 percent of values from every binary source, Doppler for 77 to 100 percent, code and snr depending on the source, and RINEX for none.
:width: 100%

Share of values for which a floating-point decoder's value differs from the decimal the archive returns (live ≠ replay), at scale 4. Higher is worse: darker cells mean more values that a live consumer and a replay disagree on.
```

**Naive ≠ exact** (values per million; higher is worse):

| Source | `pseudorange_m` | `phase_cyc` | `doppler_hz` | `cn0_dbhz` |
| --- | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | 21 | 99 | 0 | 0 |
| RTCM 3 MSM7 (B) | 21 | 104 | 0 | 0 |
| SBF MeasEpoch | 0 | 103 | 221 | 0 |
| SBF Meas3 | 29 | 165 | 400,490 | 0 |
| BINEX | 0 | 124 | 0 | 0 |
| Receiver format P | 0 | 0 | 0 | 0 |
| RINEX 2.11 | 0 | 0 | — | 0 |
| RINEX 3 (A) | 0 | 0 | 0 | 0 |
| RINEX 3 (B) | 0 | 0 | 0 | 0 |

- **Live and replay disagree for nearly every binary phase and Doppler**, unless the real-time side also delivers the stored decimal. RINEX never disagrees, because its text is already decimal.
- **`pseudorange_m` and `cn0_dbhz` depend on the source.** Where the wire value is already a whole number of grid steps (C/N₀ in 1/16 dB-Hz, ranges in millimetres), the exact value is on the grid. A floating-point decoder may still compute a different double for it: the BINEX and SBF MeasEpoch `pseudorange_m` and the BINEX `cn0_dbhz` differences are in the last one or two bits of the double (at most 7·10⁻⁹ m and 7·10⁻¹⁵ dB-Hz), but they still make live and replayed values unequal.
- **Producers that round their doubles do not match producers that quantize at decode.** The mismatch is small for `pseudorange_m` and `phase_cyc` (up to 165 per million) but not zero, and large where a decoder computes in single precision (SBF Meas3 Doppler, 40%). That is why the schema requires quantizing at decode.

### All measurements

| Source | Observable | Values | Live ≠ replay, s3 | Live ≠ replay, s4 | Naive ≠ exact, s3 (ppm) | Naive ≠ exact, s4 (ppm) | Max \|live − replay\|, s4 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RTCM 3 MSM7 (A) | `pseudorange_m` | 7,631,429 | 100.000% | 99.996% | 2 | 21 | 5e-05 |
| RTCM 3 MSM7 (A) | `phase_cyc` | 7,625,725 | 99.998% | 99.983% | 10 | 99 | 5e-05 |
| RTCM 3 MSM7 (A) | `doppler_hz` | 6,653,712 | 100.000% | 100.000% | 0 | 0 | 5e-05 |
| RTCM 3 MSM7 (A) | `cn0_dbhz` | 7,631,429 | 48.195% | 0.000% | 0 | 0 | 0 |
| RTCM 3 MSM7 (B) | `pseudorange_m` | 4,037,392 | 99.999% | 99.997% | 0 | 21 | 5e-05 |
| RTCM 3 MSM7 (B) | `phase_cyc` | 4,036,996 | 99.999% | 99.984% | 9 | 104 | 5e-05 |
| RTCM 3 MSM7 (B) | `doppler_hz` | 3,788,745 | 100.000% | 100.000% | 0 | 0 | 5e-05 |
| RTCM 3 MSM7 (B) | `cn0_dbhz` | 4,037,392 | 41.681% | 0.000% | 0 | 0 | 0 |
| SBF MeasEpoch | `pseudorange_m` | 489,152 | 22.446% | 22.446% | 0 | 0 | 7.5e-09 |
| SBF MeasEpoch | `phase_cyc` | 477,565 | 99.998% | 99.983% | 15 | 103 | 5e-05 |
| SBF MeasEpoch | `doppler_hz` | 489,152 | 97.743% | 77.205% | 4,964 | 221 | 5e-05 |
| SBF MeasEpoch | `cn0_dbhz` | 489,152 | 0.000% | 0.000% | 0 | 0 | 0 |
| SBF Meas3 | `pseudorange_m` | 1,134,606 | 76.202% | 76.200% | 3 | 29 | 5e-05 |
| SBF Meas3 | `phase_cyc` | 1,093,788 | 99.998% | 99.983% | 16 | 165 | 5e-05 |
| SBF Meas3 | `doppler_hz` | 1,134,574 | 99.878% | 99.879% | 43,274 | 400,490 | 0.00034 |
| SBF Meas3 | `cn0_dbhz` | 1,134,606 | 49.751% | 0.000% | 0 | 0 | 0 |
| BINEX | `pseudorange_m` | 27,667,341 | 23.497% | 23.497% | 0 | 0 | 7.5e-09 |
| BINEX | `phase_cyc` | 27,654,343 | 99.998% | 99.983% | 13 | 124 | 5e-05 |
| BINEX | `doppler_hz` | 27,220,619 | 96.875% | 93.749% | 0 | 0 | 5e-05 |
| BINEX | `cn0_dbhz` | 27,667,341 | 29.854% | 29.854% | 0 | 0 | 7.1e-15 |
| Receiver format P | `pseudorange_m` | 904,656 | 96.168% | 92.344% | 0 | 0 | 5e-05 |
| Receiver format P | `phase_cyc` | 904,656 | 99.976% | 99.952% | 0 | 0 | 5e-05 |
| Receiver format P | `doppler_hz` | 904,656 | 96.909% | 93.774% | 0 | 0 | 5e-05 |
| Receiver format P | `cn0_dbhz` | 904,656 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 2.11 | `pseudorange_m` | 692,899 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 2.11 | `phase_cyc` | 493,644 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 2.11 | `cn0_dbhz` | 498,646 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (A) | `pseudorange_m` | 1,284,174 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (A) | `phase_cyc` | 1,212,574 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (A) | `doppler_hz` | 1,214,259 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (A) | `cn0_dbhz` | 1,284,174 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (B) | `pseudorange_m` | 1,057,758 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (B) | `phase_cyc` | 982,488 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (B) | `doppler_hz` | 994,525 | 0.000% | 0.000% | 0 | 0 | 0 |
| RINEX 3 (B) | `cn0_dbhz` | 1,057,758 | 0.000% | 0.000% | 0 | 0 | 0 |

How to read it:

- **Live ≠ replay** is lower than 100% where the source's values already sit on the grid. Examples: BINEX `pseudorange_m` (23%), SBF MeasEpoch `pseudorange_m` (22%), and `cn0_dbhz` at scale 4 for RTCM MSM7 and SBF Meas3, whose steps of 1/16 dB-Hz are exact with four digits. RINEX is 0% everywhere.
- **Max |live − replay|** checks the first column: it can be at most half a quantum, 5·10⁻⁴ at scale 3 and 5·10⁻⁵ at scale 4. SBF Meas3 Doppler is the one row above that limit (3.4·10⁻⁴), which shows that its single-precision decode has lost information the wire carried.
- **Naive ≠ exact** grows 7–10 times from scale 3 to scale 4: the finer grid leaves less room for floating-point error. It is 0 for format P, whose values are exact in `float64`.
- **Single precision.** SBF Meas3 Doppler computed in single precision differs from the exact value for 40% of values at scale 4 (4% at scale 3).
- **Ties at scale 3.** SBF MeasEpoch reports Doppler in units of 10⁻⁴ Hz, so at scale 3 every value ending in 5 is an exact tie, and floating-point rounding resolves 0.5% of values the wrong way. At scale 4 there are no ties.

## Velocity

Each row computes time-differenced carrier-phase velocity twice over the same 143,871 epochs from 40 BINEX streams and compares the two solutions epoch by epoch: the share of epochs where both are bit-identical, and the RMS and maximum of their difference.

```{figure} figures/repro-velocity.svg
:name: fig-adr002-repro-velocity
:alt: Dumbbell chart on a log scale of velocity differences. Quantizing at decode gives no difference in any epoch. A float64 live path differs from scale-3 replay by 0.54 mm/s RMS and 66 mm/s at most, and from scale-4 replay by 0.07 and 19. Two producers that round differently differ by 0.004 and 0.002 mm/s RMS.
:width: 100%

Velocity differences between two solutions computed from different inputs, RMS and maximum of the largest axis, with the share of bit-identical epochs.
```

| Solution A                    | Solution B                                    | Bit-identical epochs | RMS difference E/N/U (mm/s) | Max difference E/N/U (mm/s) |
| ----------------------------- | --------------------------------------------- | -------------------: | --------------------------- | --------------------------- |
| Live, quantized at decode     | Replay from archive, scale 3 or 4             |                 100% | 0                           | 0                           |
| Live, `float64` decoder       | Replay of scale-4 archive                     |                   0% | 0.04 / 0.03 / 0.07          | 13 / 5 / 19                 |
| Live, `float64` decoder       | Replay of scale-3 archive                     |                   0% | 0.24 / 0.25 / 0.54          | 20 / 39 / 66                |
| Producer quantizing at decode | Producer rounding its `float64`, both scale 4 |               99.64% | 0.001 / 0.001 / 0.002       | 0.04 / 0.08 / 0.38          |
| Producer quantizing at decode | Producer rounding its `float64`, both scale 3 |               99.96% | 0.002 / 0.003 / 0.004       | 0.23 / 0.27 / 0.44          |

### Where the largest differences come from

Epochs whose solutions differ by more than 1 mm/s on any axis, how many of those used a different number of satellites in the two solutions, and the largest difference among epochs that used the same number of satellites:

| Comparison | Scale | Epochs > 1 mm/s | Of which, satellite count differs | All epochs where satellite count differs | Max difference, same satellite count, E/N/U (mm/s) |
| --- | ---: | ---: | ---: | ---: | --- |
| Live, quantized at decode vs replay | 3 | 0 | 0 | 0 | 0.00 / 0.00 / 0.00 |
| Live, `float64` decoder vs replay | 3 | 2,950 | 36 | 91 | 20.50 / 38.73 / 57.21 |
| Exact vs rounded-double producers | 3 | 0 | 0 | 0 | 0.23 / 0.27 / 0.44 |
| Live, quantized at decode vs replay | 4 | 0 | 0 | 0 | 0.00 / 0.00 / 0.00 |
| Live, `float64` decoder vs replay | 4 | 20 | 5 | 9 | 1.28 / 0.93 / 3.07 |
| Exact vs rounded-double producers | 4 | 0 | 0 | 0 | 0.04 / 0.08 / 0.38 |

At scale 3, most large differences occur with the same satellites: weak satellite geometry amplifies the input differences. At scale 4 those shrink about tenfold, and the remaining outliers are epochs where a tiny input difference changes which satellites pass cycle-slip screening. Raising the scale shrinks the gap between live and replayed results but never closes it. Only quantization at decode, applied by every producer, makes them identical.
