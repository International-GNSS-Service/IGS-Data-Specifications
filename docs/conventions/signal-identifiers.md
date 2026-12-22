# Signal Identifiers

This document defines canonical signal identifier conventions and carrier frequencies for the IGS Data Lakehouse.

## Structure

Signals are identified in context of their [`constellation`](./satellite-identifiers.md) using the `signal` column:

1. **`constellation` (String):** Canonical constellation identifier (see [Satellite Identifiers](./satellite-identifiers.md)).
2. **`signal` (String):** Represents the **frequency band and tracking mode/attribute** (e.g., `1C`, `2W`, `5Q`).

   In RINEX 3/4, observation codes are three characters (`tna`): observable type (`t ∈ {C, L, D, S}`), band digit (`n`), and attribute (`a`). Because the observation schema separates observable types into dedicated columns (`pseudorange_m`, `phase_cyc`, `doppler_hz`, `cn0_dbhz`), the leading type character is dropped and `signal` stores only the band+attribute (`na`) pair.

   > [!TIP]
   > For FDMA signals, the exact carrier frequency is determined by combining the band's base frequency and channel spacing below with the row's `fcn` column.

## Assigning `signal` Identifiers

- **Classical GNSS constellations (`G`, `R`, `E`, `C`, `J`, `I`, `S`)** use the band and attribute codes defined in RINEX 4.02 §5.2.17 (Tables 10–16).
- **Blank attributes are not permitted.** Every stored `signal` MUST specify a concrete tracking attribute.
- **Identifiers are immutable.** Once assigned, a `signal` code never changes. If a future RINEX version introduces a new code for an already-registered signal, the canonical `signal` stays the same and only the RINEX mapping is updated.

## Canonical Signal Registry

The following tables define the canonical `signal` codes, frequency bands, carrier frequencies, and tracking modes for each constellation.

### GPS Signals (`G`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1C`** | L1   | `1575.42`       | C/A             |       |
| **`1S`** | L1   | `1575.42`       | L1C (D)         |       |
| **`1L`** | L1   | `1575.42`       | L1C (P)         |       |
| **`1X`** | L1   | `1575.42`       | L1C (D+P)       |       |
| **`1P`** | L1   | `1575.42`       | P (AS off)      |       |
| **`1W`** | L1   | `1575.42`       | Z-tracking and similar (AS on) | |
| **`1Y`** | L1   | `1575.42`       | Y               |       |
| **`1M`** | L1   | `1575.42`       | M               |       |
| **`1N`** | L1   | `1575.42`       | Codeless        | No pseudorange (`pseudorange_m` is null). |
| **`1R`** | L1   | `1575.42`       | M (RMP antenna) |       |
| **`2C`** | L2   | `1227.60`       | C/A             |       |
| **`2D`** | L2   | `1227.60`       | L1(C/A) + (P2-P1) (semi-codeless) | |
| **`2S`** | L2   | `1227.60`       | L2C (M)         |       |
| **`2L`** | L2   | `1227.60`       | L2C (L)         |       |
| **`2X`** | L2   | `1227.60`       | L2C (M+L)       |       |
| **`2P`** | L2   | `1227.60`       | P (AS off)      |       |
| **`2W`** | L2   | `1227.60`       | Z-tracking and similar (AS on) | |
| **`2Y`** | L2   | `1227.60`       | Y               |       |
| **`2M`** | L2   | `1227.60`       | M               |       |
| **`2N`** | L2   | `1227.60`       | Codeless        | No pseudorange (`pseudorange_m` is null). |
| **`2R`** | L2   | `1227.60`       | M (RMP antenna) |       |
| **`5I`** | L5   | `1176.45`       | I               |       |
| **`5Q`** | L5   | `1176.45`       | Q               |       |
| **`5X`** | L5   | `1176.45`       | I+Q             |       |

> [!NOTE]
> **GPS Anti-Spoofing (AS):** Various techniques may be used by GPS receivers to track the encrypted GPS P(Y)-Code during Antispoofing (AS). In view of different properties of the resulting observations, which need to be considered in the observation modelling, distinct attributes are used to unambiguously distinguish the respective observations.
> - True codeless (squaring-type) receivers use `N`
> - Semi-codeless receivers tracking L1 C/A and L2 via codeless techniques use `D`
> - Z-tracking and similar under AS use `W`
> - Y-code tracking receivers (e.g., SAASM) use `Y`

### GLONASS Signals (`R`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1C`** | G1   | $1602 + k \times 9/16$ | C/A             | FDMA ($k =$ `fcn`, spacing 562.5 kHz). |
| **`1P`** | G1   | $1602 + k \times 9/16$ | P               | FDMA ($k =$ `fcn`, spacing 562.5 kHz). |
| **`4A`** | G1a  | `1600.995`             | L1OCd           | CDMA (`fcn` is null).                  |
| **`4B`** | G1a  | `1600.995`             | L1OCp           | CDMA (`fcn` is null).                  |
| **`4X`** | G1a  | `1600.995`             | L1OCd + L1OCp   | CDMA (`fcn` is null).                  |
| **`2C`** | G2   | $1246 + k \times 7/16$ | C/A             | FDMA ($k =$ `fcn`, spacing 437.5 kHz). |
| **`2P`** | G2   | $1246 + k \times 7/16$ | P               | FDMA ($k =$ `fcn`, spacing 437.5 kHz). |
| **`6A`** | G2a  | `1248.06`              | L2CSI           | CDMA (`fcn` is null).                  |
| **`6B`** | G2a  | `1248.06`              | L2OCp           | CDMA (`fcn` is null).                  |
| **`6X`** | G2a  | `1248.06`              | L2CSI + L2OCp   | CDMA (`fcn` is null).                  |
| **`3I`** | G3   | `1202.025`             | I               | CDMA (`fcn` is null).                  |
| **`3Q`** | G3   | `1202.025`             | Q               | CDMA (`fcn` is null).                  |
| **`3X`** | G3   | `1202.025`             | I+Q             | CDMA (`fcn` is null).                  |

> [!NOTE]
> For GLONASS FDMA bands (`G1`, `G2`), RINEX 4.02 Table 11 gives $k = -7$ to $+12$; RTCM 3 legacy messages (1009–1012) can encode up to $+13$.

### Galileo Signals (`E`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1A`** | E1   | `1575.42`       | A PRS           |       |
| **`1B`** | E1   | `1575.42`       | B OS data       |       |
| **`1C`** | E1   | `1575.42`       | C OS pilot      |       |
| **`1X`** | E1   | `1575.42`       | B+C             |       |
| **`1Z`** | E1   | `1575.42`       | A+B+C           |       |
| **`5I`** | E5a  | `1176.45`       | I F/NAV OS      |       |
| **`5Q`** | E5a  | `1176.45`       | Q no data       |       |
| **`5X`** | E5a  | `1176.45`       | I+Q             |       |
| **`7I`** | E5b  | `1207.140`      | I I/NAV OS/CS/SoL |     |
| **`7Q`** | E5b  | `1207.140`      | Q no data       |       |
| **`7X`** | E5b  | `1207.140`      | I+Q             |       |
| **`8I`** | E5 (E5a+E5b) | `1191.795` | I            |       |
| **`8Q`** | E5 (E5a+E5b) | `1191.795` | Q            |       |
| **`8X`** | E5 (E5a+E5b) | `1191.795` | I+Q          |       |
| **`6A`** | E6   | `1278.75`       | A PRS           |       |
| **`6B`** | E6   | `1278.75`       | B C/NAV CS      |       |
| **`6C`** | E6   | `1278.75`       | C no data       |       |
| **`6X`** | E6   | `1278.75`       | B+C             |       |
| **`6Z`** | E6   | `1278.75`       | A+B+C           |       |

### BeiDou Signals (`C`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`2I`** | B1   | `1561.098`      | I (B1I signal)  | BDS-2/3 |
| **`2Q`** | B1   | `1561.098`      | Q               | BDS-2/3 |
| **`2X`** | B1   | `1561.098`      | I+Q             | BDS-2/3 |
| **`1D`** | B1C  | `1575.42`       | Data            | BDS-3 |
| **`1P`** | B1C  | `1575.42`       | Pilot           | BDS-3 |
| **`1X`** | B1C  | `1575.42`       | Data+Pilot      | BDS-3 |
| **`1S`** | B1A  | `1575.42`       | Data            | BDS-3 |
| **`1L`** | B1A  | `1575.42`       | Pilot           | BDS-3 |
| **`1Z`** | B1A  | `1575.42`       | Data+Pilot      | BDS-3 |
| **`5D`** | B2a  | `1176.45`       | Data            | BDS-3 |
| **`5P`** | B2a  | `1176.45`       | Pilot           | BDS-3 |
| **`5X`** | B2a  | `1176.45`       | Data+Pilot      | BDS-3 |
| **`7I`** | B2   | `1207.140`      | I (B2I signal)  | BDS-2 |
| **`7Q`** | B2   | `1207.140`      | Q               | BDS-2 |
| **`7X`** | B2   | `1207.140`      | I+Q             | BDS-2 |
| **`7D`** | B2b  | `1207.140`      | Data            | BDS-3 |
| **`7P`** | B2b  | `1207.140`      | Pilot           | BDS-3 |
| **`7Z`** | B2b  | `1207.140`      | Data+Pilot      | BDS-3 |
| **`8D`** | B2 (B2a+B2b) | `1191.795` | Data         | BDS-3 |
| **`8P`** | B2 (B2a+B2b) | `1191.795` | Pilot        | BDS-3 |
| **`8X`** | B2 (B2a+B2b) | `1191.795` | Data+Pilot   | BDS-3 |
| **`6I`** | B3   | `1268.52`       | I               | BDS-2/3 |
| **`6Q`** | B3   | `1268.52`       | Q               | BDS-2/3 |
| **`6X`** | B3   | `1268.52`       | I+Q             | BDS-2/3 |
| **`6D`** | B3A  | `1268.52`       | Data            | BDS-3 |
| **`6P`** | B3A  | `1268.52`       | Pilot           | BDS-3 |
| **`6Z`** | B3A  | `1268.52`       | Data+Pilot      | BDS-3 |

### QZSS Signals (`J`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1C`** | L1   | `1575.42`       | C/A             |       |
| **`1E`** | L1   | `1575.42`       | C/B             |       |
| **`1S`** | L1   | `1575.42`       | L1C (D)         |       |
| **`1L`** | L1   | `1575.42`       | L1C (P)         |       |
| **`1X`** | L1   | `1575.42`       | L1C (D+P)       |       |
| **`1Z`** | L1   | `1575.42`       | L1S / L1-SAIF   | Used for both Block I L1-SAIF and updated L1S. |
| **`2S`** | L2   | `1227.60`       | L2C (M)         |       |
| **`2L`** | L2   | `1227.60`       | L2C (L)         |       |
| **`2X`** | L2   | `1227.60`       | L2C (M+L)       |       |
| **`5I`** | L5   | `1176.45`       | I               |       |
| **`5Q`** | L5   | `1176.45`       | Q               |       |
| **`5X`** | L5   | `1176.45`       | I+Q             |       |
| **`5D`** | L5   | `1176.45`       | L5S (I)         |       |
| **`5P`** | L5   | `1176.45`       | L5S (Q)         |       |
| **`5Z`** | L5   | `1176.45`       | L5S (I+Q)       |       |
| **`6S`** | L6   | `1278.75`       | L6D             | Code 1 of L61 (Block I) and L62 (Block II/III). |
| **`6L`** | L6   | `1278.75`       | L6P             | Code 2 (pilot) of L61 (Block I). |
| **`6X`** | L6   | `1278.75`       | L6 (D+P)        |       |
| **`6E`** | L6   | `1278.75`       | L6E             | Code 2 of L62 (Block II/III). |
| **`6Z`** | L6   | `1278.75`       | L6 (D+E)        |       |

> [!NOTE]
> QZSS L1Sb is omitted here because it is covered under [SBAS (`S`) signal codes](#sbas-signals-s).

### NavIC / IRNSS Signals (`I`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1D`** | L1   | `1575.42`       | Data            |       |
| **`1P`** | L1   | `1575.42`       | Pilot           |       |
| **`1X`** | L1   | `1575.42`       | Data+Pilot      |       |
| **`5A`** | L5   | `1176.45`       | A SPS           |       |
| **`5B`** | L5   | `1176.45`       | B RS (D)        |       |
| **`5C`** | L5   | `1176.45`       | C RS (P)        |       |
| **`5X`** | L5   | `1176.45`       | B+C             |       |
| **`9A`** | S    | `2492.028`      | A SPS           |       |
| **`9B`** | S    | `2492.028`      | B RS (D)        |       |
| **`9C`** | S    | `2492.028`      | C RS (P)        |       |
| **`9X`** | S    | `2492.028`      | B+C             |       |

### SBAS Signals (`S`)

| `signal` | Band | Frequency (MHz) | Channel or Code | Notes |
| -------- | ---- | --------------- | --------------- | ----- |
| **`1C`** | L1   | `1575.42`       | C/A             |       |
| **`5I`** | L5   | `1176.45`       | I               |       |
| **`5Q`** | L5   | `1176.45`       | Q               |       |
| **`5X`** | L5   | `1176.45`       | I+Q             |       |

## RINEX Normalization

Producers MUST strip the leading observable type (`C`, `L`, `D`, `S`) from RINEX 3/4 observation codes and route each value to its corresponding measurement column (`pseudorange_m`, `phase_cyc`, `doppler_hz`, `cn0_dbhz`) under the canonical `signal` code above.

- **RINEX `X` pseudo-observations** (receiver channel numbers) are not stored as signals.
- **RINEX 2.11** observation codes lack an attribute character and MUST be resolved to a concrete `signal` code at ingest per Appendix A of the [Observations Schema](../schemas/observations/v1/observation-spec.md#appendix-a-rinex-2-11-signal-code-mapping).

> [!NOTE]
> The canonical signal tables above follow RINEX 4.02 §5.2.17 (Tables 10–16).