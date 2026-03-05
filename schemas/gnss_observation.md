# Observation Schema

The canonical observation schema is defined independently of the physical storage engine. Implementations may use:

- Columnar table formats
- Multidimensional array stores
- Data lake table layers
- Equivalent cloud-native structured storage


---

## Overview

| Column | Type | Required | Description |
|------|------|------|------|
| [station_id](#station_id) | string | Yes | Globally unique station identifier |
| [session_id](#session_id) | string | No | Source discriminator (streaming or file-based) |
| [epoch](#epoch) | timestamp(μs) | Yes | GPS timestamp |
| [epoch_pico](#epoch_pico) | int | Yes | Picosecond remainder |
| [epoch_flag](#epoch_flag) | int | No | RINEX epoch flag |
| [clock_offset](#clock_offset) | double | Yes | Receiver clock offset |
| [constellation](#constellation) | string | Yes | GNSS system identifier |
| [satellite](#satellite) | int | Yes | Satellite identifier (PRN or slot) |
| [channel](#channel) | string | Yes | Signal channel |
| [phase](#phase) | double (null) | Yes | Carrier phase observation |
| [code](#code) | double (null) | Yes | Pseudorange observation |
| [snr](#snr) | double (null) | Yes | Signal-to-noise ratio |
| [doppler](#doppler) | double (null) | Yes | Doppler observation |
| [loss_of_lock](#loss_of_lock) | bool (null) | Yes | Loss-of-lock indicator |
| [half_cycle_ambiguity](#half_cycle_ambiguity) | bool (null) | Yes | Half-cycle ambiguity indicator |
| [signal_strength](#signal_strength) | int (null) | No | Signal strength indicator |
| [lock_time_indicator](#lock_time_indicator) | int (null) | No | RTCM lock time indicator |

---

# Field Details

## station_id
**Type:** string  
**Required:** Yes  

Globally unique station identifier.

---

## session_id
**Type:** string  
**Required:** No  

Discriminator for source of data from this station.

*Note*: Information should be kept in a separate table and referenced here.

Examples:
- streaming (MSM5, MSM7)
- file-based

---

## epoch
**Type:** timestamp(μs)  
**Required:** Yes  

GPS time.

Example:
`2026-02-24T00:00:00.000`

---

## epoch_pico
**Type:** int  
**Required:** Yes  

Picosecond remainder used for high precision timestamps (RINEX 4.02).

---

## epoch_flag
**Type:** int  
**Required:** No  

Epoch flag as defined in RINEX.

---

## clock_offset
**Type:** double  
**Required:** Yes  

Receiver clock offset.

---

## constellation
**Type:** string  
**Required:** Yes  

GNSS system identifier.

Allowed values:

| Value | System |
|------|------|
| G | GPS |
| R | GLONASS |
| E | Galileo |
| C | BeiDou |
| I | IRNSS |
| J | QZSS |
| S | SBAS |

---

## satellite
**Type:** int  
**Required:** Yes  

Satellite identifier according to RINEX convention.

Rules:

- **G, E, C, I** → PRN  
- **R** → slot number  
- **S** → PRN − 100

---

## channel
**Type:** string  
**Required:** Yes  

Signal channel identifier.

Example: `1X`

---

## phase
**Type:** double (nullable)  
**Required:** Yes  

Carrier phase observation.

---

## code
**Type:** double (nullable)  
**Required:** Yes  

Pseudorange observation.

---

## snr
**Type:** double (nullable)  
**Required:** Yes  

Raw signal-to-noise ratio.

---

## doppler
**Type:** double (nullable)  
**Required:** Yes  

Doppler observation.

---

## loss_of_lock
**Type:** bool (nullable)  
**Required:** Yes  

Loss-of-lock indicator.

Sources:
- **RINEX:** bit 0 of LLI  
- **RTCM:** inferred from `lock_time_indicator` reset

---

## half_cycle_ambiguity
**Type:** bool (nullable)  
**Required:** Yes  

Half-cycle ambiguity indicator.

Sources:
- **RINEX:** bit 1 of LLI  
- **RTCM:** DF420  
- **SBF:** `ObsInfo` parameter bit 2

---

## signal_strength
**Type:** int (nullable)  
**Required:** No  

Signal strength indicator.

Note: equal value imposed for code and phase observations.

---

## lock_time_indicator
**Type:** int (nullable)  
**Required:** No  

Lock time indicator as defined in RTCM.
