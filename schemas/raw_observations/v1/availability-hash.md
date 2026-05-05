# GNSS Observation Availability Hash

**Version:** 1.0.0

**Domain:** Storage & Data Synchronization

## 1. Overview

To enable trustless, high-speed synchronization across the IGS network, data centers must be able to mathematically prove they possess the same _inventory_ of GNSS observations.

Historically, GNSS data centers synchronized archives by comparing file metadata—primarily filenames and file sizes. This approach is highly imprecise. A daily RINEX file's byte-size varies wildly depending on metadata in the header, the compression format used (e.g., Hatanaka, gzip, etc.), or the specific software that generated it. Because byte-for-byte file hashing is impossible across different RINEX formats, verifying the actual content of the archives across data centers basically couldn't be done at scale.

To transition from opaque file-management to true data interoperability, we define a row-level "fingerprint" for GNSS observation data that hashes the dimensions of the observation (Time, Constellation, Satellite, Signal) alongside a mask of which observables are present. The resulting hash is stored as `av_hash` in the [GNSS Availability Schema](./availability-spec.md) and serves as the primary synchronization primitive across data centers.

### 1.1 Scope & Limitations

**This is an inventory check, not a value-integrity check.** The availability hash verifies that two data centers possess the same _set_ of observations — that is, the same epochs, constellations, satellites, signals, and observable types. It does **not** verify the measurement values themselves (pseudorange, carrier phase, Doppler, SNR magnitudes). Two centers could hold identical observation availability where individual measurement values differ (e.g., due to a processing bug or bit-rot in stored values), and the availability hash would still match.

Value-level integrity is a separate concern that must be addressed through other mechanisms (e.g., checksums over measurement payloads, or direct value comparison during data exchange).

## 2. Algorithm Specification

The required hashing algorithm is **`xxHash64`**.

- **Why xxHash64?** It is a non-cryptographic hash function optimized for extreme CPU throughput (10+ GB/s). It natively outputs a 64-bit integer, which maps directly to the standard `BIGINT` type in Apache Iceberg and standard SQL query engines (e.g., Trino, Spark) without risk of overflow or casting errors.

- **Disclaimer:** This is a state-fingerprinting algorithm, not a cryptographic security algorithm.

## 3. The Canonical Byte Payload (18 Bytes)

To maximize ingestion throughput (zero-allocation hashing) and ensure cross-platform consistency (avoiding string delimiters and C-struct padding), the inputs must be packed into a strict **18-byte binary payload** before being passed to the hasher.

### 3.1 Strict Encoding Rules

1. **Byte Order:** All multi-byte integers MUST be encoded in **Little-Endian** byte order.
2. **Padding:** No alignment padding bytes may be inserted between fields. The payload must be exactly 18 bytes.
3. **Strings:** ASCII characters are encoded as raw bytes.

### 3.2 Payload Layout

| Byte Offset | Field               | Type      | Size    | Description                                                                                                                                                                                                                                |
| ----------- | ------------------- | --------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `0-7`       | **Epoch**           | `uint64`  | 8 bytes | Microseconds since the Unix Epoch (Midnight, Jan 1, 1970) expressed in **GPS Time** (i.e., without UTC leap-second corrections).                                                                                                            |
| `8-11`      | **Epoch Fraction**  | `uint32`  | 4 bytes | Sub-microsecond remainder expressed in picoseconds (valid range: `0–999,999`). Derived from the `epoch_ns_ps` field in the [Observation Schema](./observation-spec.md). Set to `0` for data sources that do not provide sub-microsecond precision. |
| `12`        | **Constellation**   | `byte`    | 1 byte  | Single ASCII character representing the GNSS constellation (e.g., `'G'`, `'E'`, `'R'` as defined in RINEX).                                                                                                                                |
| `13-14`     | **PRN**             | `uint16`  | 2 bytes | Satellite PRN number.                                                                                                                                                                                                                      |
| `15-16`     | **Signal**          | `[2]byte` | 2 bytes | Standard 2-character RINEX 3 observation code (e.g., `'1C'`, `'2W'`).                                                                                                                                                                      |
| `17`        | **Observable Mask** | `uint8`   | 1 byte  | An 8-bit mask indicating which observables are present and non-null for this epoch (see [bit definition](#observable-mask-bit-definitions)).                                                                                               |

#### 3.2.1 Observable Mask Bit Definitions

A bit value of `0` means the observable is missing (or null) for this epoch; `1` means it is present. For example, a mask of `0b00000011` (`0x03`) indicates that Code and Phase are present, while Doppler and SNR are absent.

| Bit | Observable | Description                                  |
| --- | ---------- | -------------------------------------------- |
| 0   | Code       | Pseudorange measurement (e.g., C1C)          |
| 1   | Phase      | Carrier phase measurement (e.g., L1C)        |
| 2   | Doppler    | Doppler shift measurement (e.g., D1C)        |
| 3   | SNR        | Signal-to-noise ratio (e.g., S1C)            |
| 4–7 | _Reserved_ | Must be set to `0` for forward compatibility |

## 4. Aggregation & The Synchronization Protocol

Generating row-level hashes is only the first step. To efficiently synchronize months or years of data without massive network overhead, these row-level hashes are aggregated in time-binned rollups (e.g., 5-minute, hourly, daily, etc.) along with our other IGS Availability fields.

### 4.1 The Rollup Mechanism: Bitwise XOR

Once the 64-bit availability hash is generated for each observation (row), it is aggregated into time bins using a **Bitwise XOR (`BIT_XOR`)** operation.

- **The Process:** If a 5-minute bin contains 3,000 observations, the bin's final availability hash is the XOR sum of all 3,000 individual 64-bit hashes.
- **The Drill-Down:** Two data centers first compare their Daily XOR hashes. If they match, the day is perfectly synchronized. If they mismatch, the sync agents query the Hourly hashes, and then the 5-Minute Bin hashes, isolating the exact missing data delta over the network using only kilobytes of metadata.

### 4.2 Why XOR?

We explicitly mandate XOR over arithmetic summation for four reasons:

1. **Commutative and Associative:** Data arrives out of order. $(A \oplus B) \oplus C$ yields the exact same 64-bit integer as $A \oplus (B \oplus C)$.
2. **Hardware Speed:** `BIT_XOR` is a native CPU instruction. It is executed instantly without complex type casting.
3. **Overflow Immunity:** Standard SQL engines (like AWS Athena, Trino, and Spark) strictly forbid integer overflow. If we used arithmetic `SUM()`, aggregating thousands of 64-bit hashes would quickly overflow. XOR never overflows the 64-bit boundary.
4. **Signed vs. Unsigned Agnosticism:** While `xxHash64` produces unsigned integers, Iceberg and JVM query engines strictly use signed integers (`BIGINT`), causing large hashes to be interpreted as negative numbers. Arithmetic `SUM()` would incorrectly subtract these values from the total without complex casting workarounds. `BIT_XOR` operates purely on bits, making it completely immune to this signed/unsigned pitfall.

### 4.3 Collision Analysis

Because we are mapping an infinite number of possible GNSS observation combinations into a finite 64-bit space, collisions are a mathematical certainty at scale. However, to understand why this protocol is mathematically safe, we must explicitly separate two distinct types of collisions:

#### 1. Internal Hash Collisions (The Birthday Paradox)

An internal collision occurs when two entirely different observations happen to generate the exact same 64-bit hash ($h(A) = h(B)$).

- **The Reality:** Due to the Birthday Paradox, at 10 Hz sampling rates over a year, the probability of an internal collision approaches 100%.
- **Why it doesn't matter:** The synchronization protocol does not require individual row uniqueness; it seeks the _symmetric difference_ between two data centers. Under XOR logic, if Observation A and Observation B collide within the same bin, they cancel each other out ($h(A) \oplus h(B) = 0$). This internal cancellation has zero impact on the sync agent's ability to detect if one of those centers is missing Observation C.

#### 2. XOR-Sum Collisions (The Actual Failure Mode)

An XOR-Sum collision is the only true mathematical failure mode of this protocol. This occurs when a data center is missing a specific set of observations, but the XOR sum of those _missing_ observations happens to evaluate to exactly zero ($\bigoplus \text{missing\_rows} = 0$).

- **The Probability:** Because `xxHash64` produces uniformly distributed outputs, the probability of any arbitrary set of missing rows perfectly canceling out to exactly zero is static: $1 / 2^{64}$ (a 0.0000000000000000054% chance).
- **The Conclusion:** This probability remains infinitesimally small whether the missing data delta is ten rows or ten million rows, making the 64-bit XOR strategy rigorously safe.

### 4.4 Dual-Verification: Hash + Count

To patch the known mathematical vulnerabilities of commutative hashing (specifically, the fact that duplicate identical rows cancel out to zero), the synchronization protocol **must always pair the XOR hash with a total observation count (`obs_count`)**.

A time bin is only considered synchronized if **both** metrics match perfectly:

1. `node_a.av_hash == node_b.av_hash`
2. `node_a.obs_count == node_b.obs_count`

This dual-verification elegantly catches all edge cases and failure modes:

- **The Phantom Duplicate:** If Center B accidentally ingests an observation twice, $h(A) \oplus h(A) = 0$, so the duplicate cancels out and the hashes will still match. However, the `obs_count` will be off by 1, triggering a repair.
- **The Double Drop:** If Center B loses two observations that happen to be an internal collision ($h(X) = h(Y)$), removing both from the aggregate won't change the final XOR sum. The hashes will match, but the `obs_count` will be off by 2, triggering a repair.
- **Structural Corruption (1-for-1 Swap):** If both centers have exactly 1,000 observations, but Center B has a structurally corrupted row ($Z$) instead of the correct row ($X$) — for example, a wrong epoch, PRN, or observable mask — the counts will match. However, the hashes will mismatch ($h(X) \neq h(Z)$), triggering a repair. Note: corruption that only affects measurement _values_ (pseudorange, carrier phase, etc.) will not be detected, as those are outside the scope of this hash — see [§1.1 Scope & Limitations](#11-scope--limitations).
- **Symmetric Substitution (Different Data, Same Count):** This is the most realistic operational failure mode. Center A has valid observations $\{X, Y\}$ that Center B dropped, but Center B ingested ghost observations $\{W, Z\}$ that Center A rejected. Both centers report the exact same `obs_count`. For the sync to fail silently, the XOR of Center A's unique data must perfectly equal the XOR of Center B's unique data ($h(X) \oplus h(Y) = h(Z) \oplus h(W)$). As established in Section 4.3, the probability of this symmetric difference perfectly colliding is $1 / 2^{64}$. The sync agent will catch the mismatch.

By storing both the `obs_count` and the `av_hash` inside the canonical `availability` metadata, data centers gain a robust, native synchronization primitive for verifying observation availability parity.

## 5. Reference Implementations

The following examples demonstrate how to correctly pack the 18-byte sequence and generate the 64-bit integer in common data engineering languages.

### 5.1 Golang Implementation

In Go, using the `encoding/binary` package ensures strict Little-Endian ordering.

```go
package sync

import (
	"encoding/binary"
	"github.com/cespare/xxhash/v2"
)

// GenerateAvailabilityHash returns the 64-bit xxHash for a GNSS observation.
func GenerateAvailabilityHash(
	epochUs uint64,        // microsecond epoch
	epochFracPs uint32,    // 0–999,999 picoseconds within microsecond
	sys byte,
	prn uint16,
	sig [2]byte,
	obsMask uint8,
) uint64 {

	var buf [18]byte

	// 1. Epoch in microseconds (8 bytes, Little-Endian)
	binary.LittleEndian.PutUint64(buf[0:8], epochUs)

	// 2. Fractional microsecond in picoseconds (4 bytes, Little-Endian)
	binary.LittleEndian.PutUint32(buf[8:12], epochFracPs)

	// 3. Constellation (1 byte)
	buf[12] = sys

	// 4. PRN (2 bytes)
	binary.LittleEndian.PutUint16(buf[13:15], prn)

	// 5. Signal Code (2 bytes)
	buf[15] = sig[0]
	buf[16] = sig[1]

	// 6. Observable Mask (1 byte)
	buf[17] = obsMask

	return xxhash.Sum64(buf[:])
}
```

### 5.2 Python Implementation

In Python, you must use the `struct` module. The format string `<QIcH2sB` is strictly required. The `<` character forces Little-Endian encoding and disables standard C-compiler padding bytes, guaranteeing the output is exactly 18 bytes.

```python
import struct
import xxhash

def generate_availability_hash(
    epoch_us: int,        # microsecond epoch (NOT nanoseconds)
    epoch_frac_ps: int,   # 0–999,999 picoseconds within microsecond
    sys: bytes,
    prn: int,
    sig: bytes,
    obs_mask: int
) -> int:
    """Generate the availability hash from observation values."""

    # Format string breakdown:
    #   '<'   : Little-Endian, no padding
    #   'Q'   : uint64 (8 bytes) - epoch in microseconds
    #   'I'   : uint32 (4 bytes) - fractional picoseconds within microsecond
    #   'c'   : char (1 byte) - constellation
    #   'H'   : uint16 (2 bytes) - PRN
    #   '2s'  : 2 bytes - signal code
    #   'B'   : uint8 (1 byte) - observable mask
    #
    # Total: 18 bytes

    packed_payload = struct.pack(
        '<QIcH2sB',
        epoch_us,
        epoch_frac_ps,
        sys,
        prn,
        sig,
        obs_mask
    )

    return xxhash.xxh64(packed_payload).intdigest()
```
