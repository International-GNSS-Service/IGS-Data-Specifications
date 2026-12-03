# GNSS Observations Integrity Hash

**Version:** 0.1.0 (draft)

**Domain:** Storage & Data Integrity

## 1. Overview

To enable trustless, high-speed synchronization across the IGS network, data centers must be able to mathematically prove they possess the same GNSS observations.

To transition from opaque file-level management to true data interoperability, we define a row-level "fingerprint" that hashes both the _dimensions_ of an observation (Epoch, Constellation, Satellite, Signal) **and** scaled _measurement values_ (pseudorange, carrier phase, Doppler, SNR, and loss-of-lock indicators), together with the FDMA frequency channel those values depend on.

The resulting hash is stored as `integrity_hash` in the [GNSS Observation Availability Schema](./availability-spec.md).

> [!NOTE]
>
> For operational details on how this hash is used to resolve conflicts across the network, refer to the [GNSS Data Synchronization Protocol](../../../sync-protocol.md).
>
> For algorithm and aggregation rationale, see [ADR-001: Distributed Hash Aggregation](../../../decisions/ADR-001.md).

### 1.1 Scope & Limitations

**This is a value-integrity check.** The integrity hash verifies that two data centers possess both the same _set_ of observations and the same _measurement values_ at a fixed precision.

> [!WARNING]
>
> **This is a state-fingerprinting algorithm, not a cryptographic security algorithm.**

The hash is sensitive to:

- Epoch time (`epoch` + `epoch_frac_ps`)
- Satellite identity (`constellation` + `satellite` — see [Satellite Identifiers](../../../conventions/satellite-identifiers.md))
- Signal code (`signal` — frequency band + attribute)
- Measurements: `code`, `phase`, `doppler`, `snr`
- FDMA frequency channel (`fcn`), required to interpret FDMA phase and Doppler
- Receiver health flags encoded in the LLI byte: `loss_of_lock`, `half_cycle_ambiguity`, `boc_tracking` (see [§3.4](#34-lli-flag-bit-definitions))

The hash is **not** sensitive to:

- RINEX header metadata, file format, or software version
- Applied bias corrections (DCB, OSB) recorded outside the canonical fields
- `station_id` — excluded from the row payload; availability bins are already scoped per station
- Other [observation schema](./observation-spec.md) columns outside the payload: `epoch_flag`, `clock_offset`, `ssi`, `lock_time`
- Vendor-defined fields (see [Schema Extensibility](../../README.md#schema-extensibility))

## 2. Algorithm Specification

The integrity fingerprint is computed in two stages:

1. **Row-level hash:** Every observation row is encoded as a fixed binary payload (see [Section 3](#3-the-canonical-byte-payload-64-bytes)) containing the row's identifying dimensions — epoch, constellation, satellite, and signal — together with its measurement values, FDMA frequency channel, and health flags. That payload is passed to **`xxHash64`** with **seed `0`**, producing a 64-bit fingerprint for the individual observation.
2. **Bin-level aggregation:** The row hashes for all observations within a time bin are combined using **bitwise XOR (`BIT_XOR`)**. The result is stored as `integrity_hash` in the [Availability Schema](./availability-spec.md).

**xxHash64** (XXH64) is a non-cryptographic hash function with a long-frozen, widely implemented output. Implementations MUST use seed `0`, the default in the reference implementations below and in engine built-ins such as Trino's `xxhash64()` and ClickHouse's `xxHash64()`. Built-ins that use a different seed or their own value encoding (e.g., Apache Spark's `xxhash64()`, seed `42`) do not produce conforming values. The 64-bit output maps directly to the standard `BIGINT` type in Apache Iceberg and SQL query engines without risk of overflow or casting errors.

## 3. The Canonical Byte Payload (64 Bytes)

To guarantee cross-platform consistency, the inputs MUST be packed into a fixed-layout **64-byte binary payload** before being passed to the hasher.

Fields are ordered from largest (`int64`) to smallest (`uint8`) so each is naturally aligned, letting a native struct map directly onto the payload on little-endian hosts, with a trailing buffer to perfectly fill the hasher's 32-byte processing stripes.

### 3.1 Strict Encoding Rules

1. **Byte Order:** All multi-byte integers MUST be encoded in **Little-Endian** byte order.
2. **Strings:** ASCII characters are encoded as raw bytes, right-padded with null bytes (`\x00`).
3. **Absent measurements:** Missing or null values are encoded as sentinel integers — see [§3.3](#33-measurement-encoding).
4. **Signal Code:** The `signal` column value is encoded as ASCII, right-padded with null bytes to 4 bytes.

### 3.2 Payload Layout

| Byte Offset | Field              | Type       | Size     | Description                                                                                                                                                         |
| :---------- | :----------------- | :--------- | :------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `0–7`       | **Epoch**          | `int64`    | 8 bytes  | The integer microsecond value of the [`epoch`](./observation-spec.md#42-time--synchronization) column (a GPS Time timestamp, no leap-second conversion).          |
| `8–15`      | **Pseudorange**    | `int64`    | 8 bytes  | Scaled pseudorange — see [§3.3](#33-measurement-encoding).                                                                                                          |
| `16–23`     | **Phase**          | `int64`    | 8 bytes  | Scaled carrier phase — see [§3.3](#33-measurement-encoding).                                                                                                        |
| `24–27`     | **Epoch Fraction** | `int32`    | 4 bytes  | Picosecond remainder within the microsecond of `epoch` (see [observation schema](./observation-spec.md#42-time--synchronization)). Set to `0` if unsupported.       |
| `28–31`     | **Doppler**        | `int32`    | 4 bytes  | Scaled Doppler — see [§3.3](#33-measurement-encoding).                                                                                                              |
| `32–35`     | **SNR**            | `int32`    | 4 bytes  | Scaled SNR — see [§3.3](#33-measurement-encoding).                                                                                                                  |
| `36–39`     | **Signal Code**    | `[4]byte`  | 4 bytes  | ASCII string, right-padded with null bytes (`\x00`). Combines frequency band and attribute (e.g., `1C\x00\x00`).                                                    |
| `40–43`     | **Satellite**      | `int32`    | 4 bytes  | Logical broadcast index, matching the [`satellite`](./observation-spec.md#43-observation-dimensions) column. See [Satellite Identifiers](../../../conventions/satellite-identifiers.md). |
| `44–47`     | **FCN**            | `int32`    | 4 bytes  | The [`fcn`](./observation-spec.md#the-fcn-field) column value, unscaled. Null (CDMA signals, or an unresolved FDMA channel) is encoded as the `math.MinInt32` [null sentinel](#332-null-sentinels). |
| `48–49`     | **Constellation**  | `[2]byte`  | 2 bytes  | Canonical constellation identifier matching `[A-Z]{1,2}` per [Satellite Identifiers](../../../conventions/satellite-identifiers.md), right-padded with null bytes (e.g., `'G\x00'` for GPS).               |
| `50`        | **LLI Flags**      | `uint8`    | 1 byte   | Packed from `loss_of_lock`, `half_cycle_ambiguity`, and `boc_tracking` — see [§3.4](#34-lli-flag-bit-definitions). Bits 3–7 MUST be `0`.                            |
| `51–63`     | **Reserved**       | `[13]byte` | 13 bytes | Strictly `\x00`. Reserved for future expansion.                                                                                                                     |

### 3.3 Measurement Encoding

Floating-point measurements are scaled and rounded to fixed-precision integers before hashing. This ensures identical values produce identical hashes regardless of floating-point behavior in the source software.

| Field       | Original Unit | Scale Factor | Detection Threshold | Null Sentinel           |
| :---------- | :------------ | :----------- | :------------------ | :---------------------- |
| Pseudorange | meters        | × 1000       | ±1 mm               | `math.MinInt64` (int64) |
| Phase       | cycles        | × 1000       | ±0.001 cycles       | `math.MinInt64` (int64) |
| Doppler     | Hz            | × 1000       | ±1 mHz              | `math.MinInt32` (int32) |
| SNR (C/N₀)  | dB-Hz         | × 100        | ±0.01 dB-Hz         | `math.MinInt32` (int32) |

#### 3.3.1 Scaling steps

The following steps MUST occur on each measurement to ensure consistent hashing.

1. Multiply the raw floating point measurement by the scale factor.
2. Round to even (banker's rounding).
3. Cast to the integer type.

#### 3.3.2 Null sentinels

Each measurement field has a null sentinel, the minimum value of its integer type:

- `math.MinInt64` = `-9223372036854775808` (`0x8000000000000000`)
- `math.MinInt32` = `-2147483648` (`0x80000000`)

The sentinel MUST be written in place of the scaled value when the raw measurement:

- is null (the observable is absent),
- is not finite (`NaN`, `+Inf`, `-Inf`), or
- falls outside the range of the field's integer type after scaling and rounding.

A stored zero `phase` or `doppler` is a value, not null (see [Missing, Invalid, and Zero Values](./observation-spec.md#46-missing-invalid-and-zero-values)): it is scaled normally, to `0`.

### 3.4 LLI Flag Bit Definitions

The observation schema stores RINEX LLI bits as native boolean columns. Before hashing, pack them into a single byte:

| Bit | Flag                 | Description                                                  |
| :-- | :------------------- | :----------------------------------------------------------- |
| 0   | Loss-of-Lock         | Cycle slip or loss of continuous phase lock since last epoch |
| 1   | Half-Cycle Ambiguity | Half-cycle ambiguity unresolved; phase may be off by 0.5 cyc |
| 2   | BOC Tracking         | BOC signal tracked in a special mode                         |

Bits 3–7 MUST be clear. `epoch_flag` and other epoch-level RINEX receiver-state enumerations are schema columns but are **not** encoded in this byte and do not affect the hash.

### 3.5 Observation schema field coverage

Complete mapping from [observation schema](./observation-spec.md) columns to the row payload:

| Schema column          | Payload location | Included |
| :--------------------- | :--------------- | :------- |
| `station_id`           | —                | No       |
| `epoch`                | bytes `0–7`      | Yes      |
| `epoch_frac_ps`        | bytes `24–27`    | Yes      |
| `clock_offset`         | —                | No       |
| `constellation`        | bytes `48–49`    | Yes      |
| `satellite`            | bytes `40–43`    | Yes      |
| `signal`               | bytes `36–39`    | Yes      |
| `fcn`                  | bytes `44–47`    | Yes      |
| `code`                 | bytes `8–15`     | Yes      |
| `phase`                | bytes `16–23`    | Yes      |
| `doppler`              | bytes `28–31`    | Yes      |
| `snr`                  | bytes `32–35`    | Yes      |
| `ssi`                  | —                | No       |
| `loss_of_lock`         | LLI bit `0`      | Yes      |
| `half_cycle_ambiguity` | LLI bit `1`      | Yes      |
| `boc_tracking`         | LLI bit `2`      | Yes      |
| `lock_time`            | —                | No       |
| `epoch_flag`           | —                | No       |

## 4. Reference Implementations

The following examples demonstrate how to correctly pack the 64-byte payload.

### 4.1 Golang Implementation

```go
package observation

import (
    "encoding/binary"
    "math"

    "github.com/cespare/xxhash/v2"
)

const (
    codeScale    = 1e3 // ±1 mm
    phaseScale   = 1e3 // ±1 milli-cycle
    dopplerScale = 1e3 // ±1 mHz
    snrScale     = 1e2 // ±0.01 dB-Hz
)

const (
    NullSentry64 int64 = math.MinInt64
    NullSentry32 int32 = math.MinInt32
)

// GetIntegrityHash computes the integrity hash for an epoch.
// Packs each observation into the 64-byte payload (§3.2) and XORs the row hashes.
func (e *Epoch) GetIntegrityHash() (h uint64) {
    var b [64]byte // zero-initialised; trailing bytes remain zero

    // Epoch-level fields (Write once)
    binary.LittleEndian.PutUint64(b[0:], uint64(e.Time.UnixMicro()))
    binary.LittleEndian.PutUint32(b[24:], uint32(e.EpochFracPs))

    for _, sat := range e.Satellites {
        binary.LittleEndian.PutUint32(b[40:], uint32(sat.SatelliteID))

        // 1–2 byte constellation ID, right-padded with nulls (e.g., "G" -> 'G', 0x00).
        // Clear both bytes first: the buffer is reused across satellites.
        b[48], b[49] = 0, 0
        copy(b[48:50], sat.Constellation)

        for _, obs := range sat.Observations {
            // 8-byte measurements
            binary.LittleEndian.PutUint64(b[8:], uint64(obs.CodeScaled()))
            binary.LittleEndian.PutUint64(b[16:], uint64(obs.PhaseScaled()))

            // 4-byte fields
            binary.LittleEndian.PutUint32(b[28:], uint32(obs.DopplerScaled()))
            binary.LittleEndian.PutUint32(b[32:], uint32(obs.SnrScaled()))

            // Signal code, right-padded with nulls to 4 bytes (e.g., "1C" -> '1', 'C', 0x00, 0x00).
            // Clear all 4 bytes first: the buffer is reused across observations.
            clear(b[36:40])
            copy(b[36:40], obs.Signal)

            // FDMA channel, or the null sentinel for CDMA signals
            binary.LittleEndian.PutUint32(b[44:], uint32(obs.FcnOrNull()))

            // 1-byte flags
            b[50] = byte(obs.Flags & 0x07)

            h ^= xxhash.Sum64(b[:])
        }
    }
    return
}
```

### 4.2 Python Implementation

In Python, use the struct module. The format string `<qqqiii4sii2sB13x` is strictly required to enforce Little-Endian encoding and the explicit 64-byte payload padding.

```python
import math
import struct
import xxhash

CODE_SCALE    = 1e3  # ±1 mm
PHASE_SCALE   = 1e3  # ±1 milli-cycle
DOPPLER_SCALE = 1e3  # ±1 mHz
SNR_SCALE     = 1e2  # ±0.01 dB-Hz

# (min, max) of each payload integer type; min is the null sentinel
INT64 = (-0x8000_0000_0000_0000, 0x7FFF_FFFF_FFFF_FFFF)
INT32 = (-0x8000_0000, 0x7FFF_FFFF)

def _scale(value: float, factor: float, int_range: tuple[int, int]) -> int:
    int_min, int_max = int_range
    null_sentinel = int_min
    if value is None or not math.isfinite(value):
        return null_sentinel
    scaled = round(value * factor)
    if not int_min <= scaled <= int_max:
        return null_sentinel
    return scaled

def generate_integrity_hash(
    epoch_us: int,           # integer microsecond value of the epoch column
    pseudorange: float,      # metres
    phase: float,            # cycles
    epoch_frac_ps: int,      # picosecond remainder within epoch microsecond
    doppler: float,          # Hz
    snr: float,              # dB-Hz
    signal_code: bytes,      # up to 4 bytes (e.g., b'1C')
    satellite: int,          # logical broadcast index (e.g., 1 for GPS PRN 1)
    fcn: int | None,         # FDMA frequency channel number; None for CDMA signals
    constellation: bytes,    # canonical 1–2 char ID (e.g., b'G'); '2s' pads with nulls
    lli_flags: int,          # packed from loss_of_lock, half_cycle_ambiguity, boc_tracking (bits 0–2)
) -> int:
    """
    Generate the 64-bit integrity hash for a single GNSS observation.

    Format breakdown (64 bytes, Little-Endian):
      '<'   : Little-Endian
      'q'x3 : int64 x3 (24 bytes) - epoch, pseudorange, phase
      'i'x3 : int32 x3 (12 bytes) - epoch_frac_ps, doppler, snr
      '4s'  : [4]byte  (4 bytes)  - Signal code string
      'i'   : int32    (4 bytes)  - Logical broadcast index (satellite)
      'i'   : int32    (4 bytes)  - FDMA frequency channel number (fcn)
      '2s'  : [2]byte  (2 bytes)  - Constellation string
      'B'   : uint8    (1 byte)   - LLI flags
      '13x' : Padding  (13 bytes) - trailing zeros
    """
    payload = struct.pack(
        '<qqqiii4sii2sB13x',
        epoch_us,
        _scale(pseudorange, CODE_SCALE,    INT64),
        _scale(phase,       PHASE_SCALE,   INT64),
        epoch_frac_ps,
        _scale(doppler,     DOPPLER_SCALE, INT32),
        _scale(snr,         SNR_SCALE,     INT32),
        signal_code,
        satellite,
        INT32[0] if fcn is None else fcn,
        constellation,
        lli_flags & 0x07
    )

    return xxhash.xxh64(payload).intdigest()
```
