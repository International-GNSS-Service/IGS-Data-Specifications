# Field Naming

This document defines canonical column naming, unit suffixes, compound-unit grammar, and nested struct conventions for the IGS Data Lakehouse.

## General Rules

- **`snake_case` only.** Column and field names MUST use lower-case ASCII letters, digits, and underscores (`_`).
- **Explicit unit suffixes on physical measurements.** Every column representing a physical quantity MUST end with an explicit unit suffix, including SI base units (`_m`, `_s`, `_hz`).
- **No unit suffix on dimensionless quantities.** Counts, flags, identifiers, indices, and pure ratios (e.g., `loss_of_lock`, `satellite`, `clock_drift` in s/s) MUST NOT carry a physical unit suffix. Count columns use the semantic suffix `_count` (e.g., `epoch_count`, `pseudorange_count`) rather than a unit.
- **Timestamp suffixes.** Columns representing instants in time follow [Time Representation](./time-representation.md) (`_gpst`, `_utc`, etc.).
- **Vendor-extension prefix.** Canonical IGS fields MUST NOT use the reserved vendor-extension prefix defined in [Vendor Identifiers](./vendor-identifiers.md#reserved-prefixes).

## Compound-Unit Grammar

- **Division** uses `_per_` (e.g., `_m_per_s`, `_tecu_per_min`).
- **Exponents** use trailing digits with no separator (e.g., `_m2` for $\text{m}^2$, `_m_per_s2` for $\text{m}/\text{s}^2$).
- **Denominator order** follows standard scientific form (e.g., `_m_per_s`, `_rad_per_s`).

## Canonical Unit Suffix Registry

The following table lists canonical unit suffixes and the physical units they represent.

| Suffix          | Physical Quantity             | Unit     | Notes                                                        |
| --------------- | ----------------------------- | -------- | ------------------------------------------------------------ |
| `_m`            | Length / distance             | m        | SI base unit (e.g., pseudorange, position, antenna offsets). |
| `_m2`           | Area / variance in distance   | m²       |                                                              |
| `_s`            | Time / duration               | s        | SI base unit (e.g., lock time, clock offset, bin duration).  |
| `_ps`           | Sub-unit time (picoseconds)   | ps       | e.g., remainder column `epoch_frac_ps`.                      |
| `_hz`           | Frequency                     | Hz       | e.g., Doppler shift.                                         |
| `_cyc`          | Carrier phase cycles          | cycles   | GNSS carrier phase cycles.                                   |
| `_dbhz`         | Carrier-to-noise density      | dB-Hz    | $C/N_0$ in decibel-hertz.                                    |
| `_deg`          | Plane angle (degrees)         | deg      |                                                              |
| `_rad`          | Plane angle (radians)         | rad      |                                                              |
| `_m_per_s`      | Velocity / range rate         | m/s      |                                                              |
| `_m_per_s2`     | Acceleration                  | m/s²     |                                                              |
| `_tecu`         | Total Electron Content (TEC)  | TECU     | $1\ \text{TECU} = 10^{16}\ \text{electrons}/\text{m}^2$.     |
| `_tecu_per_min` | Rate of change of TEC (ROTI)  | TECU/min |                                                              |

> [!NOTE]
> New unit suffixes MUST be registered here through a change to this specification before being used in canonical schemas.

## Nested Structs

Whether inner struct fields carry unit suffixes depends on whether the struct is homogeneous:

- **Homogeneous reusable structs** (all value fields represent a single quantity, such as `stats`) keep inner fields unitless and inherit their unit from the parent column name:
  - **`stats`** (summary statistics): `count` (dimensionless), `sum`, `sum_sq` (squared unit), `min`, `max`. A column named `cn0_dbhz` of type `stats` holds $C/N_0$ statistics in dB-Hz, while `satellites_per_epoch` of type `stats` holds dimensionless satellite counts.
- **Heterogeneous structs** (fields represent different quantities or units) MUST follow the normal naming rules on each inner field individually, including unit and time-scale suffixes.
