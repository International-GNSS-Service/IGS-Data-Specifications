# IGS Web Services Product Registry

This registry defines the canonical scientific boundaries, products, and major versions supported by the IGS Web Services.

## Product Domains

### Observations Products

The raw physics of GNSS signals as recorded by the receiver hardware.

| Product | Status  | Aspects                                  | Description                                                                                   |
| :------ | :------ | :--------------------------------------- | --------------------------------------------------------------------------------------------- |
| `raw`   | `vnext` | `availability`, `data`, `metadata`, `qa` | High-fidelity RF measurements (Phase, Code, Doppler, SNR) and receiver-reported health flags. |

### Orbit Products

The spatial state, timing, and relative geometry of the satellite constellation.

| Product       | Version | Aspects                  | Description                                                                                       |
| :------------ | :------ | :----------------------- | ------------------------------------------------------------------------------------------------- |
| `precise`     | planned | `data`, `metadata` (TBD) | High-accuracy post-processed satellite state vectors and clock corrections (typically 15min/30s). |
| `broadcast`   | planned | `data` (TBD)             | Broadcast ephemeris and clock parameters derived directly from navigation messages.               |
| `position`    | planned | `data`, `metadata` (TBD) | Evaluated Geocentric X,Y,Z coordinates and satellite clock offsets for specific epochs.           |
| `topocentric` | planned | `data` (TBD)             | Evaluated observer-to-satellite geometry (Azimuth, Elevation, Slant Range) from a defined origin. |

### Bias Products

Hardware-specific signal delays required for high-precision carrier-phase processing.

| Product     | Version | Aspects                  | Description                                                                                  |
| :---------- | :------ | :----------------------- | -------------------------------------------------------------------------------------------- |
| `satellite` | planned | `data`, `metadata` (TBD) | Satellite-specific hardware delays (Observable Specific Biases or Differential Code Biases). |
| `receiver`  | planned | `data`, `metadata` (TBD) | Station-specific delays inherent in the receiver/antenna hardware chain.                     |

### Position Products

The estimated terrestrial coordinates of ground-based tracking stations.

| Product     | Version | Aspects                                        | Description                                                                                |
| :---------- | :------ | :--------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `ac`        | planned | `data`, `metadata` (TBD)                       | Daily network-processed coordinate solutions provided by IGS Analysis Centers.             |
| `high_rate` | planned | `availability`, `data`, `metadata`, `qa` (TBD) | High-frequency (typically 1Hz) epoch-by-epoch kinematic coordinates (e.g., PPP solutions). |

### Velocity Products

The rate of change of station coordinates over time.

| Product      | Version | Aspects                                        | Description                                                                                |
| :----------- | :------ | :--------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `tdcp`       | planned | `availability`, `data`, `metadata`, `qa` (TBD) | First-class kinematic velocities derived from Time-Differenced Carrier Phase measurements. |
| `trajectory` | planned | `data`, `metadata` (TBD)                       | Long-term secular and tectonic rate models derived from multi-year position time-series.   |

## Changelog

- 2026-04-04 intial product registry draft
