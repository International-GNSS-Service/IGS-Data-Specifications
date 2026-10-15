# Satellite Identifiers

This document defines canonical constellation and satellite identifier conventions for the IGS Data Lakehouse.

## Compound Key

Space vehicles are identified using a compound key:

1. **`constellation` (String):** Defines the satellite system or network of transmitting space vehicles.

   Consists of **one or two capital letters** matching the regex `[A-Z]{1,2}`.

2. **`satellite` (Integer):** Represents the **logical** transmitter or broadcast index within a constellation.

   Strictly decoupled from the physical hardware (e.g., Space Vehicle Number / SVN).

   > [!TIP]
   > The physical SVN can be resolved using temporal joins against external satellite metadata tables.

## Assigning `constellation` Identifiers

- **Single-letter identifiers** are reserved for the constellations that already have a RINEX system identifier, and match it (`G`, `R`, `E`, `C`, `J`, `I`, `S`). No new single-letter identifiers are assigned.
- **Two-letter identifiers** are assigned by the IGS to new constellations as they are formalized.
- **Identifiers are immutable.** Once assigned, an identifier never changes. If a RINEX version later assigns its own system identifier to a constellation, the canonical identifier stays the same and only the RINEX mapping in the table below is updated.

## Canonical Identifiers

The following table defines the canonical `constellation` identifiers, the meaning of the `satellite` integer within each constellation, and how it relates to the RINEX Space Vehicle Identifier (SVID).

| System / Network  | `constellation` | `satellite` Meaning        | Example `satellite` | Example RINEX SVID | Notes                                         |
| ----------------- | --------------- | -------------------------- | ------------------- | ------------------ | --------------------------------------------- |
| GPS               | **`G`**         | Broadcast PRN              | `1`                 | `G01`              |                                               |
| GLONASS           | **`R`**         | Orbital Slot Number (1–24) | `9`                 | `R09`              | Applies to both FDMA and modern CDMA signals. |
| Galileo           | **`E`**         | Broadcast PRN              | `2`                 | `E02`              |                                               |
| BeiDou            | **`C`**         | Broadcast PRN              | `21`                | `C21`              |                                               |
| QZSS              | **`J`**         | Broadcast PRN              | `195`               | `J03`              | See [RINEX Normalization](#rinex-normalization). |
| NavIC (IRNSS)     | **`I`**         | Broadcast PRN              | `4`                 | `I04`              |                                               |
| SBAS (WAAS, etc.) | **`S`**         | Broadcast PRN              | `120`               | `S20`              | See [RINEX Normalization](#rinex-normalization). |

## RINEX Normalization

RINEX observation files pack the constellation and satellite into a 3-character SVID and, for some constellations, shift the number to fit its two-digit field. Producers MUST decode the SVID to the canonical `(constellation, satellite)` pair; no RINEX encoding shifts are carried forward.

- **GPS, GLONASS, Galileo, BeiDou, NavIC:** `satellite` equals the two-digit SVID number (e.g., `G01` → `(G, 1)`).
- **SBAS:** `satellite = nn + 100` (e.g., `S20` → `(S, 120)`).
- **QZSS:** `satellite` is the PRN broadcast on the observed signal, decoded from the SVID per RINEX 4.02 Table 6. For the primary PRN range, `satellite = nn + 192` (e.g., `J03` → `(J, 195)`). Signals that QZSS broadcasts under a different PRN range are stored under that PRN, so one QZSS vehicle may appear under more than one `satellite` value.

> [!NOTE]
> The `satellite` semantics follow RINEX 4.02 §4.5 — Satellite numbers.
