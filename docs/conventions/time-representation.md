# Time Representation

This document defines canonical timestamp naming, timezone-awareness rules, and sub-unit precision conventions for the IGS Data Lakehouse.

## Time-Scale Suffixes

Every timestamp column across IGS product schemas MUST carry an explicit lowercase time-scale suffix so that GNSS/atomic timestamps and UTC system timestamps cannot be silently mixed.

| Suffix  | Time Scale                 | Status   | Typical Use                                         |
| ------- | -------------------------- | -------- | --------------------------------------------------- |
| `_gpst` | GPS Time (GPST)            | Active   | Observation epochs, time bins, GNSS product times.  |
| `_utc`  | Coordinated Universal Time | Active   | Operational, ingest, publish, and write timestamps. |
| `_gst`  | Galileo System Time (GST)  | Reserved | Future constellation-native product schemas.        |
| `_bdt`  | BeiDou Time (BDT)          | Reserved | Future constellation-native product schemas.        |
| `_tai`  | International Atomic Time  | Reserved | Future atomic-scale product schemas.                |
| `_tt`   | Terrestrial Time (TT)      | Reserved | Future geodetic/relativistic product schemas.       |

- **No bare timestamp names.** Timestamp columns MUST NOT omit a time-scale suffix (e.g., use `epoch_gpst`, not `epoch`).
- **Immutability.** Once assigned to a schema field, a time-scale suffix MUST NOT change in place; changing a column's time scale is a breaking schema change.

## Physical Storage Types

The physical storage type distinguishes continuous GNSS/atomic scales from UTC so query engines and serializers do not apply erroneous timezone or leap-second conversions. Each schema specifies its own timestamp resolution (`<unit>`, such as `us` or `ns`) based on precision needs and format support (e.g., Iceberg v2 `timestamp` uses `us`, while Iceberg v3 adds `timestamp_ns`).

| Time Scale Class                    | Suffixes                               | Apache Iceberg                   | Parquet                           | Apache Arrow                        |
| ----------------------------------- | -------------------------------------- | -------------------------------- | --------------------------------- | ----------------------------------- |
| Non-UTC GNSS / atomic scales        | `_gpst`, `_gst`, `_bdt`, `_tai`, `_tt` | `timestamp` / `timestamp_ns`     | `INT64` (`isAdjustedToUTC=false`) | `timestamp[<unit>]` (`tz=None`)     |
| Operational / system UTC timestamps | `_utc`                                 | `timestamptz` / `timestamptz_ns` | `INT64` (`isAdjustedToUTC=true`)  | `timestamp[<unit>, tz="UTC"]`       |

- **Naive storage for GNSS/atomic scales.** Non-UTC timestamps MUST be stored as timezone-naive timestamps (no timezone adjustment). Consumers MUST interpret the stored value directly in the scale named by the column suffix.
- **Timezone-aware storage for UTC.** UTC timestamps MUST be stored as timezone-aware timestamps normalized to UTC.
- **No silent mixing.** Producers and consumers MUST NOT implicitly cast between naive GNSS/atomic timestamps and timezone-aware UTC timestamps without applying an explicit scale conversion (e.g., the GPST–UTC leap-second offset valid at that instant).

> [!TIP]
> - **Match literal timezone-awareness to the column.** Filter naive GNSS/atomic columns (`_gpst`, etc.) with timezone-naive literals (e.g., SQL `TIMESTAMP '2026-02-24 00:00:00'`, Arrow `tz=None`).
> - **Convert query bounds, not columns.** When querying from a UTC window, apply the GPST–UTC leap-second offset to the boundary values rather than wrapping the column in a cast or arithmetic expression, which can disable partition pruning and statistics pushdown.

## Sub-Unit Precision

When a schema requires finer resolution than its base timestamp type provides, it MAY pair the base timestamp column (`<name>_<scale>`) with a non-negative integer remainder column (`<name>_frac_<unit>`).

- The full instant is `<base> + <base_frac_<unit>>` in the remainder column's unit.
- The remainder MUST always be non-negative and strictly less than one base timestamp tick. Producers MUST NOT encode negative remainders or roll over into the remainder column.

For example, the v1 observations schema stores microsecond base timestamps with picosecond remainders for lossless compatibility with RINEX 4.02:

| Field (Example) | Type            | Required | Description                                                                             |
| --------------- | --------------- | -------- | --------------------------------------------------------------------------------------- |
| `epoch_gpst`    | `timestamp(us)` | **Yes**  | Base timestamp in GPS Time (naive, no timezone adjustment).                             |
| `epoch_frac_ps` | `int32`         | **Yes**  | Picosecond remainder within the microsecond of `epoch_gpst` (valid range: `0–999,999`). |
