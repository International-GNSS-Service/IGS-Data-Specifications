# GNSS / Geodetic Station Metadata Specification

**Name:** GeodesyLD - A Linked Data model for geodetic observatories based on OGC SensorML and JSON-LD.

**Version:** 0.1.0

**Domain:** Metadata

**Standards Alignment:** OGC SensorML 2.0, O&M, JSON-LD, GeoSPARQL

## 1. Concept & Purpose

This specification defines a **modern geodetic metadata model** for representing geodetic observatories and instrumentation in a machine-readable and FAIR-compliant manner.

The model integrates concepts from:

- GeodesyML
- OGC SensorML 2.0
- OGC Observations & Measurements
- GGOS site registry architecture

while simplifying historical complexities.

The specification supports:

- multi-technique geodetic observatories
- stable site and station identifiers
- instrument deployments and configuration history
- local tie networks between techniques
- linked-data interoperability using JSON-LD

Supported techniques include:

- GNSS (IGS)
- VLBI (IVS)
- SLR (ILRS)
- DORIS (IDS)
- future geodetic techniques

## 2. Conceptual Model

Geodetic observatories are structured in **four spatial levels**.

```
[GeodeticSite]
   | hostsMonument
   v
[Monument] --- hasMarker ---> [Marker] <--- referenceMarker --- [TechniqueStation]
   |                            |                                 |
   |                            |                                 |
   |                            |                                 v
   |                            |                             [Deployment]
   |                            |                                 |
   |                            |                                 |
   |                            |                                 v
   |                            |                             [Device] <--- connectedTo ---> [Device]
   |                            |                                 |
   |                            |                                 v
   |                            |                             [Calibration]
   |                            |
   |                            +--- localTie --> [Marker] (other)
   |
   +--- hasLocalTie --> [LocalTie] --> [Marker] (other)
   
[Marker] --- coLocation ---> [Marker] (other technique)
[Marker] --- environmentalEffect ---> [EnvironmentalEffect]

[ObservationSession] ---> madeBy [Device], observes [TechniqueStation]

[Organization] ---> operates/owns ---> [GeodeticSite], [TechniqueStation], [LocalTie], [EnvironmentalEffect]
```

**All geodetic measurements reference a Marker.**

Technique stations are anchored to markers rather than directly to sites.

This enables:

- multiple techniques at one site
- multiple markers per monument
- moving instrumentation
- local tie surveys

## 3. Technique Model

Technique stations are **abstract entities** specialized by technique.

```
TechniqueStation (abstract)
├── GNSSStation
├── VLBIStation
├── SLRStation
└── DORISStation
```

Each technique may define additional properties.

## 4. Core Entities

### 4.1 GeodeticSite

Represents a **physical geodetic observatory location**.

| Attribute      | Type               | Cardinality | Notes                  |
| -------------- | ------------------ | ----------- | ---------------------- |
| siteID         | URI                | 1           | persistent identifier  |
| name           | string             | 1           | human readable         |
| geometry       | Polygon            | 1           | site boundary          |
| city           | string             | 1           | nearest city           |
| state          | string             | 0..1        | administrative region  |
| country        | URI                | 1           | ISO country code       |
| tectonicPlate  | URI                | 0..1        | geological plate       |
| geologicalType | URI                | 0..1        | bedrock / sediment etc |
| soilType       | URI                | 0..1        | soil classification    |
| managedBy      | Organization       | 1           | site owner             |
| hostsMonument  | Monument[]         | 0..*        | monuments at site      |
| hostsStation   | TechniqueStation[] | 0..*        | technique stations     |
| hasLocalTie    | LocalTie[]         | 0..*        | local tie measurements |

### 4.2 Monument

A **stable physical structure** supporting geodetic markers.

Examples:

- GNSS pillar
- VLBI antenna foundation
- SLR telescope base
- building rooftop mount

| Attribute        | Type         | Cardinality | Notes                            |
| ---------------- | ------------ | ----------- | -------------------------------- |
| monumentID       | URI          | 1           | unique identifier                |
| name             | string       | 0..1        | human readable                   |
| locatedAt        | GeodeticSite | 1           | parent site                      |
| type             | URI          | 1           | pillar / dome / building         |
| geometry         | Geometry     | 1           | approximate location             |
| foundationType   | URI          | 0..1        | rock / concrete etc              |
| constructionYear | integer      | 0..1        | year monument was built          |
| stabilityClass   | enum         | 0..1        | stable / semi-stable / temporary |
| notes            | string       | 0..1        | additional description           |
| hasMarker        | Marker[]     | 1..*        | markers on monument              |

### 4.3 Marker

A **precise geodetic reference point**.

Markers define the **coordinate reference for all techniques**.

| Attribute           | Type                  | Cardinality | Notes / Examples                                                                             |
| ------------------- | --------------------- | ----------- | -------------------------------------------------------------------------------------------- |
| markerID            | URI                   | 1           | Persistent marker ID, e.g., `https://geodesy.org/marker/POTS-GNSS`                           |
| name                | string                | 0..1        | Human-readable name, e.g., `"GNSS Pillar Marker"`                                            |
| locatedAt           | Monument              | 1           | Parent monument                                                                              |
| type                | URI                   | 1           | Mount type, e.g., `https://vocab.geodesy.org/marker-type/gnss-antenna-mount`                 |
| domesNumber         | string                | 0..1        | DOMES number for GNSS marker, e.g., `"12345M001"`                                            |
| coordinates         | CartesianCoordinate[] | 0..*        | XYZ coordinates over time                                                                    |
| geometry            | Geometry              | 1           | Approximate position                                                                         |
| notes               | string                | 0..1        | Remarks or historical info                                                                   |
| environmentalEffect | EnvironmentalEffect[] | 0..*        | Effects like multipath, obstruction, snow; permanent or episodic                             |
| coLocation          | Marker[]              | 0..*        | Other markers at the same monument for different techniques, e.g., `["marker:POTS-SLR-MRK"]` |

### 4.4 Cartesian Coordinate

Represents coordinates of a marker in a reference frame.

| Attribute      | Type         | Cardinality | Notes / Examples                                                                                  |
| -------------- | ------------ | ----------- | ------------------------------------------------------------------------------------------------- |
| x              | float        | 1           | X coordinate in meters, e.g., `3875000.123`                                                       |
| y              | float        | 1           | Y coordinate in meters, e.g., `138500.456`                                                        |
| z              | float        | 1           | Z coordinate in meters, e.g., `5030000.789`                                                       |
| referenceFrame | URI          | 1           | Reference frame of the coordinates, e.g., `https://vocab.geodesy.org/reference-frame/ITRF2020`    |
| validTime      | TimeInterval | 1           | Time period during which these coordinates are valid, e.g., `{ "start": "2020-01-01T00:00:00Z" }` |

Example frames:

- ITRF2020
- ETRF2000

### 4.5 TechniqueStation (Abstract)

Represents a **technique-specific observing system**.

| Attribute           | Type         | Cardinality | Notes / Examples                                                                    |
| ------------------- | ------------ | ----------- | ----------------------------------------------------------------------------------- |
| stationID           | URI          | 1           | Persistent station identifier, e.g., `https://schema.geodesy.org/station/POTS-GNSS` |
| techniqueType       | URI          | 1           | GNSS / VLBI / SLR / DORIS                                                           |
| referenceMarker     | Marker       | 1           | Marker anchoring the station                                                        |
| operatedBy          | Organization | 1           | Organization responsible for station operations                                     |
| identifiers         | Identifier[] | 0..*        | Registry IDs, e.g., IGS, IVS, ILRS                                                  |
| deployments         | Deployment[] | 0..*        | Historical or current deployments of devices                                        |
| installedDevices    | Device[]     | 0..*        | Devices currently installed or used in deployments                                  |
| memberOfNetworks    | Network[]    | 0..*        | Networks the station belongs to, e.g., IGS, EUREF                                   |
| servedByDataCenters | DataCenter[] | 0..*        | Data centers handling data from this station                                        |
| status              | URI          | 0..1        | `active` / `inactive`                                                               |
| notes               | string       | 0..1        | Any additional remarks                                                              |

### 4.6 Station Identifiers

Stations may have **multiple registry identifiers**.

| Attribute | Type   | Notes / Examples                                                                                 |
| --------- | ------ | ------------------------------------------------------------------------------------------------ |
| scheme    | enum   | Identification scheme used, e.g., `"IGS"`, `"IVS"`, `"networkID"`                                |
| value     | string | Identifier value within that scheme, e.g., `"14106M001"` (DOMES number), `"POTS"` (station code) |

Examples:

```
IGS: POTS00DEU
IVS: POTSDAM
ILRS: 7841
```

### 4.7 Deployment

Represents the **installation of devices at a station**.

Devices exist independently of deployments.

| Attribute    | Type               | Cardinality | Notes / Examples                                                                                                                     |
| ------------ | ------------------ | ----------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| deploymentID | URI                | 1           | Unique identifier for the deployment event, e.g., `https://geodesy.org/deployment/POTS-GNSS-2020`                                    |
| deploys      | Device[]           | 1..*        | Devices installed as part of the deployment, e.g., `["device:POTS-ANT-01", "device:POTS-RX-01", "device:POTS-CLOCK-01"]`             |
| locatedAt    | TechniqueStation   | 1           | Station where the deployment occurs, e.g., `station:POTS-GNSS`                                                                       |
| connections  | DeviceConnection[] | 0..*        | Device connections established in this deployment, e.g., `["connection:POTS-RF", "connection:POTS-CLOCK"]`                           |
| validTime    | TimeInterval       | 1           | Time period during which the deployment configuration is valid, e.g., `{start: "2020-01-01T00:00:00Z", end: "2024-03-01T00:00:00Z"}` |

### 4.8 Manufacturer

| Attribute      | Type                    | Cardinality | Notes                                                   |
| -------------- | ----------------------- | ----------- | ------------------------------------------------------- |
| manufacturerID | string (UUID / URI)     | 1           | Unique identifier for the manufacturer                  |
| name           | string                  | 1           | Full manufacturer name                                  |
| country        | URI (CodeList: Country) | 0..1        | Country of origin / headquarters                        |
| website        | URI                     | 0..1        | Official manufacturer website                           |
| contactPoint   | Contact                 | 0..*        | Email / phone / contact person                          |
| produces       | DeviceType[]            | 0..*        | List of device types produced (Antenna, Receiver, etc.) |

### 4.9 Device

Represents any instrument used in geodetic observations.

| Attribute           | Type         | Cardinality | Notes/Examples                          |
| ------------------- | ------------ | ----------- | --------------------------------------- |
| deviceID            | URI          | 1           | Persistent device identifier            |
| deviceType          | URI          | 1           | Antenna, Receiver, Radome, Clock, etc.  |
| manufacturer        | Manufacturer | 1           | Vendor information                      |
| model               | URI          | 1           | Device model from controlled vocabulary |
| serialNumber        | string       | 0..1        | Manufacturer serial number              |
| pid                 | URI          | 0..1        | Persistent identifier (DOI, Handle)     |
| calibration         | URI          | 0..*        | Link to calibration report              |
| calibrationDate     | xsd:date     | 0..*        | Date(s) of calibration                  |
| notes               | string       | 0..1        | Any additional remarks                  |

Devices may be reused across deployments.

### 4.10 DeviceConnection

Represents **instrument wiring or signal connections**.

| Attribute      | Type   | Notes / Examples                                                                                 |
| -------------- | ------ | ------------------------------------------------------------------------------------------------ |
| fromDevice     | Device | Source device of the connection, e.g., `device:POTS-ANT-01` (GNSS antenna)                       |
| toDevice       | Device | Target device receiving the signal or data, e.g., `device:POTS-RX-01` (GNSS receiver)            |
| connectionType | enum   | Type of connection between devices, e.g., `"rf"`, `"ethernet"`, `"serial"`, `"clock"`, `"power"` |

Examples:

- RF cable
- clock signal
- fiber link

## 5. Device Types

### 5.1 Antenna

| Attribute       | Type     | Cardinality | Notes / Examples                                                                      |
| --------------- | -------- | ----------- | ------------------------------------------------------------------------------------- |
| markerVector    | Vector3D | 1           | XYZ offset from reference marker to antenna phase center, e.g., `{x:0.0,y:0.0,z:2.0}` |
| alignmentTrueN  | float    | 1           | Alignment to True North in degrees, e.g., `0.0`                                       |
| referenceMarker | Marker   | 1           | Marker where the antenna is installed                                                 |

### 5.2 Receiver

| Attribute                | Type   | Cardinality | Notes / Examples                                     |
| ------------------------ | ------ | ----------- | ---------------------------------------------------- |
| firmwareVersion          | string | 0..1        | Receiver firmware, e.g., `"v2.1.0"`                  |
| supportedConstellations  | URI[]  | 1..*        | GNSS constellations, e.g., `[GPS, GLONASS, GALILEO]` |
| elevationCutoff          | float  | 0..1        | Minimum elevation angle in degrees, e.g., `0.0`      |
| temperatureStabilization | object | 0..1        | `{target: 20.0, range: 2.0}`                         |

### 5.3 Radome

| Attribute | Type   | Cardinality | Notes / Examples                      |
| --------- | ------ | ----------- | ------------------------------------- |
| material  | string | 1           | Radome material, e.g., `"fiberglass"` |

### 5.4 Cable

| Attribute | Type   | Cardinality | Notes / Examples                               |
| --------- | ------ | ----------- | ---------------------------------------------- |
| type      | string | 1           | Cable type, e.g., `"RF"`, `"fiber"`, `"power"` |
| length    | float  | 1           | Cable length in meters, e.g., `10.0`           |

### 5.5 External Clock

| Attribute         | Type   | Cardinality | Notes / Examples                                                        |
| ----------------- | ------ | ----------- | ----------------------------------------------------------------------- |
| frequencyStandard | string | 1           | Type of frequency standard, e.g., `"rubidium"`, `"cesium"`, `"H-maser"` |
| outputSignals     | enum[] | 1..*        | Signals provided, e.g., `["10MHz","1PPS"]`                              |
| accuracy          | object | 0..1        | Accuracy specification, e.g., `{value: 1e-12, unit: "s/s"}`             |

Examples:

- Rubidium
- Cesium
- Hydrogen maser

Outputs:

- 10 MHz
- 1 PPS

### 5.6 Meteorological Sensor

| Attribute       | Type   | Cardinality | Notes / Examples                                                             |
| --------------- | ------ | ----------- | ---------------------------------------------------------------------------- |
| capabilities    | enum[] | 1..*        | Measurement types, e.g., `["temperature","pressure","humidity","wind"]`      |
| accuracy        | map    | 0..1        | Accuracy per capability, e.g., `{"temperature": {"value": 0.1,"unit":"°C"}}` |
| referenceMarker | Marker | 1           | Marker at which sensor is installed                                          |

## 6. Local Tie Network

Local ties define **high-precision vectors between markers**.

| Attribute        | Type         | Cardinality | Notes / Examples                                                              |
| ---------------- | ------------ | ----------- | ----------------------------------------------------------------------------- |
| fromMarker       | Marker       | 1           | Starting marker of the local tie vector                                       |
| toMarker         | Marker       | 1           | Target marker of the vector                                                   |
| vector           | Vector3D     | 1           | XYZ vector between markers in meters, e.g., `{x: -0.012, y: 0.003, z: 0.005}` |
| covariance       | Matrix       | 0..1        | Covariance matrix of vector measurement (optional)                            |
| measurementEpoch | TimeInstant  | 1           | Date/time of measurement, e.g., `"2022-06-01T12:00:00Z"`                      |
| surveyedBy       | Organization | 1           | Organization performing the survey                                            |
| surveyMethod     | string       | 0..1        | Method used, e.g., `"total-station"` or `"GNSS baseline"`                     |

Accuracy often reaches **millimeter level**.

## 7. Observation Session

Represents an **observing campaign or data session**.

| Attribute  | Type             | Cardinality | Notes / Examples                                                                                  |
| ---------- | ---------------- | ----------- | ------------------------------------------------------------------------------------------------- |
| sessionID  | URI              | 1           | Persistent identifier for the session, e.g., `https://schema.geodesy.org/session/POTS-2023-01`    |
| madeBy     | Device[]         | 1..*        | Devices recording observations, e.g., receiver, antenna, meteorological sensor                    |
| observes   | TechniqueStation | 1           | Station being observed, e.g., `https://schema.geodesy.org/station/POTS-GNSS`                      |
| resultTime | TimeInterval     | 1           | Time range covered by session, e.g., `{start:"2023-01-01T00:00:00Z", end:"2023-01-01T23:59:59Z"}` |
| doi        | URI[]            | 0..*        | Digital Object Identifiers for data products, e.g., `["https://doi.org/10.xxxx"]`                 |
| license    | string[]         | 0..*        | License(s) under which session data is published, e.g., `["CC-BY-4.0"]`                           |

## 8. Organization

| Attribute    | Type         | Cardinality | Notes / Examples                                                                                   |
| ------------ | ------------ | ----------- | -------------------------------------------------------------------------------------------------- |
| identifier   | URI          | 1           | Persistent ID, e.g., ROR or GRID URI                                                               |
| name         | string       | 1           | Full human-readable name                                                                           |
| country      | URI          | 1           | ISO country code, e.g., `https://vocab.geodesy.org/country/DEU`                                    |
| addresses    | Address[]    | 0..*        | Physical mailing addresses                                                                         |
| contactPoint | Contact[]    | 0..*        | Email, phone, role-specific contacts                                                               |
| memberOf     | Organization | 0..1        | Parent organization if any                                                                         |
| roles        | URI[]        | 0..*        | Roles in site/station/device management, e.g., `https://vocab.geodesy.org/organization-role/owner` |

Recommended identifiers:

- ROR
- GRID

### 8.1 Address

| Attribute  | Type   | Cardinality | Notes / Examples       |
| ---------- | ------ | ----------- | ---------------------- |
| street     | string | 1           | Street name and number |
| city       | string | 1           | City or locality       |
| state      | string | 0..1        | State / province       |
| postalCode | string | 0..1        | ZIP / postal code      |
| country    | URI    | 1           | ISO country code URI   |

### 8.2 Contact

| Attribute | Type   | Cardinality | Notes / Examples                              |
| --------- | ------ | ----------- | --------------------------------------------- |
| name      | string | 0..1        | Name of the contact person                    |
| email     | string | 0..1        | Email address                                 |
| phone     | string | 0..1        | Phone number, with country code               |
| role      | enum   | 0..1        | Contact role, e.g., technical, administrative |

## 9. Environmental Effect

| Attribute      | Type             | Cardinality | Notes / Examples                                                         |
| -------------- | ---------------- | ----------- | ------------------------------------------------------------------------ |
| effectID       | URI              | 1           | Unique effect ID, e.g., `https://schema.geodesy.org/effect/POTS-RF-01`   |
| type           | URI              | 1           | Controlled vocabulary, e.g., `local-effect-type:multipath`               |
| effectDuration | URI              | 1           | Controlled vocabulary, e.g., `local-effect-duration:permanent`           |
| description    | string           | 1           | Human-readable description, e.g., `"Nearby building reflecting signals"` |
| startTime      | TimeInstant      | 0..1        | Only for episodic effects                                                |
| endTime        | TimeInstant      | 0..1        | Only for episodic effects                                                |
| severity       | string / enum    | 0..1        | Optional: qualitative or quantitative, e.g., `"high"`, `"5cm snow"`      |
| notes          | string           | 0..1        | Additional remarks                                                       |

# 10. Data Center

A Data Center represents an organization responsible for **collecting, archiving, and distributing geodetic data** from stations.

| Attribute    | Type         | Cardinality | Notes / Examples                                               |
| ------------ | ------------ | ----------- | -------------------------------------------------------------- |
| identifier   | URI          | 1           | Persistent ID, e.g., ROR or GRID URI                           |
| name         | string       | 1           | Full name of the data center                                   |
| country      | URI          | 1           | ISO country code URI                                           |
| contactPoint | Contact[]    | 0..*        | Emails, phones, technical contacts                             |
| memberOf     | Organization | 0..1        | Parent organization, if any                                    |
| roles        | URI[]        | 0..*        | Controlled vocabulary: `archive`, `processing`, `distribution` |
| networks     | Network[]    | 0..*        | Networks hosted by this data center                            |

# 11. Network

A Network groups stations by operational, organizational, or scientific purposes.

| Attribute          | Type               | Cardinality | Notes / Examples                             |
| ------------------ | ------------------ | ----------- | -------------------------------------------- |
| identifier         | URI                | 1           | Persistent ID, e.g., IGS network URI         |
| name               | string             | 1           | Human-readable network name                  |
| techniqueType      | URI                | 1           | GNSS / VLBI / SLR / DORIS                    |
| managingDataCenter | DataCenter[]       | 1..*        | Link(s) to the responsible data center(s)    |

# 12. Example GNSS Station (POTS00DEU)

Example JSON-LD representation.

```json
{
  "@context": {
    "geo": "http://www.opengis.net/ont/geosparql#",
    "schema": "https://schema.org/",
    "geod": "https://schema.geodesy.org/",
    "site": "https://schema.geodesy.org/site/",
    "monument": "https://schema.geodesy.org/monument/",
    "marker": "https://schema.geodesy.org/marker/",
    "station": "https://schema.geodesy.org/station/",
    "deployment": "https://schema.geodesy.org/deployment/",
    "device": "https://schema.geodesy.org/device/",
    "connection": "https://schema.geodesy.org/connection/",
    "localtie": "https://schema.geodesy.org/localtie/",
    "effect": "https://schema.geodesy.org/effect/"
  },
  "@graph": [
    {
      "@id": "site:POTS",
      "@type": "geod:GeodeticSite",
      "name": "Potsdam Geodetic Observatory",
      "city": "Potsdam",
      "state": "Brandenburg",
      "country": "https://vocab.geodesy.org/country/DEU",
      "tectonicPlate": "https://vocab.geodesy.org/tectonic-plate/EURASIAN",
      "hostsMonument": ["monument:POTS-PILLAR"],
      "hostsStation": ["station:POTS-GNSS"],
      "hasLocalTie": ["localtie:POTS-GNSS-SLR-2022"]
    },
    {
      "@id": "monument:POTS-PILLAR",
      "@type": "geod:Monument",
      "name": "GNSS Main Pillar",
      "type": "https://vocab.geodesy.org/monument-type/pillar",
      "locatedAt": "site:POTS",
      "constructionYear": 1995,
      "geometry": {
        "@type": "geo:Point",
        "geo:asWKT": "POINT(13.064 52.380 120.5)"
      },
      "hasMarker": ["marker:POTS-GNSS-MRK"]
    },
    {
      "@id": "marker:POTS-GNSS-MRK",
      "@type": "geod:Marker",
      "name": "Potsdam GNSS Marker",
      "type": "https://vocab.geodesy.org/marker-type/gnss-antenna-mount",
      "locatedAt": "monument:POTS-PILLAR",
      "coordinates": [
        {
          "@type": "geod:CartesianCoordinate",
          "x": 3875000.123,
          "y": 138500.456,
          "z": 5030000.789,
          "referenceFrame": "https://vocab.geodesy.org/reference-frame/ITRF2020",
          "validTime": { "start": "2020-01-01" }
        }
      ]
    },
    {
      "@id": "station:POTS-GNSS",
      "@type": "geod:GNSSStation",
      "stationID": "https://pid.geodesy.org/...",
      "techniqueType": "GNSS",
      "referenceMarker": "marker:POTS-GNSS-MRK",
      "identifiers": [
        { "scheme": "IGS", "value": "POTS00DEU" }
      ],
      "operatedBy": "https://ror.org/04z8jg394",
      "deployments": ["deployment:POTS-GNSS-2020"],
      "status": "active",
      "coLocationEffects": [
        {
          "@type": "geod:Effect",
          "effectType": "environment",
          "description": "Nearby RF sources",
          "temporalType": "permanent"
        },
        {
          "@type": "geod:Effect",
          "effectType": "multipath",
          "description": "Local multipath from surrounding buildings",
          "temporalType": "permanent"
        },
        {
          "@type": "geod:Effect",
          "effectType": "obstruction",
          "description": "Snow accumulation on antenna",
          "temporalType": "episodic"
        }
      ]
    },
    {
      "@id": "deployment:POTS-GNSS-2020",
      "@type": "geod:Deployment",
      "locatedAt": "station:POTS-GNSS",
      "validTime": { "start": "2020-01-01" },
      "deploys": ["device:POTS-ANT-01", "device:POTS-RX-01", "device:POTS-CLOCK-01", "device:POTS-MET-01"],
      "connections": ["connection:POTS-RF", "connection:POTS-CLOCK", "connection:POTS-MET"]
    },
    {
      "@id": "device:POTS-ANT-01",
      "@type": "geod:Antenna",
      "deviceType": "https://vocab.geodesy.org/device-type/gnss-antenna",
      "manufacturer": "https://vocab.geodesy.org/manufacturer/leica",
      "model": "https://vocab.geodesy.org/antenna-model/LEIAR25",
      "serialNumber": "123456",
      "referenceMarker": "marker:POTS-GNSS-MRK",
      "markerVector": { "x": 0.0, "y": 0.0, "z": 2.0 },
      "alignmentTrueN": 0.0
    },
    {
      "@id": "device:POTS-RX-01",
      "@type": "geod:Receiver",
      "deviceType": "https://vocab.geodesy.org/device-type/gnss-receiver",
      "manufacturer": "https://vocab.geodesy.org/manufacturer/leica",
      "model": "https://vocab.geodesy.org/receiver-model/GR50",
      "serialNumber": "987654",
      "firmwareVersion": "2.1.0",
      "supportedConstellations": [
        "https://vocab.geodesy.org/constellation/GPS",
        "https://vocab.geodesy.org/constellation/GLONASS",
        "https://vocab.geodesy.org/constellation/GALILEO",
        "https://vocab.geodesy.org/constellation/BEIDOU"
      ],
      "elevationCutoff": 0.0
    },
    {
      "@id": "device:POTS-CLOCK-01",
      "@type": "geod:ExternalClock",
      "deviceType": "https://vocab.geodesy.org/device-type/external-clock",
      "manufacturer": "https://vocab.geodesy.org/manufacturer/microchip",
      "model": "https://vocab.geodesy.org/external-clock-model/5071A",
      "frequencyStandard": "cesium",
      "outputSignals": ["10MHz", "1PPS"]
    },
    {
      "@id": "device:POTS-MET-01",
      "@type": "geod:MeteorologicalSensor",
      "deviceType": "https://vocab.geodesy.org/device-type/met-sensor",
      "manufacturer": "https://vocab.geodesy.org/manufacturer/vaisala",
      "model": "https://vocab.geodesy.org/meteorological-sensor-model/PTU300",
      "capabilities": ["temperature", "pressure", "humidity"]
    },
    {
      "@id": "connection:POTS-RF",
      "@type": "geod:DeviceConnection",
      "fromDevice": "device:POTS-ANT-01",
      "toDevice": "device:POTS-RX-01",
      "connectionType": "rf-cable"
    },
    {
      "@id": "connection:POTS-CLOCK",
      "@type": "geod:DeviceConnection",
      "fromDevice": "device:POTS-CLOCK-01",
      "toDevice": "device:POTS-RX-01",
      "connectionType": "clock-signal"
    },
    {
      "@id": "connection:POTS-MET",
      "@type": "geod:DeviceConnection",
      "fromDevice": "device:POTS-MET-01",
      "toDevice": "device:POTS-RX-01",
      "connectionType": "serial-link"
    },
    {
      "@id": "localtie:POTS-GNSS-SLR-2022",
      "@type": "geod:LocalTie",
      "fromMarker": "marker:POTS-GNSS-MRK",
      "toMarker": "marker:POTS-SLR-MRK",
      "vector": { "x": -12.345, "y": 3.210, "z": 5.678 },
      "measurementEpoch": "2022-06-01",
      "surveyMethod": "total-station"
    },
    {
      "@id": "https://ror.org/04z8jg394",
      "@type": "geod:Organization",
      "name": "GFZ Helmholtz Centre for Geosciences",
      "country": "https://vocab.geodesy.org/country/DEU",
      "addresses": [
        {
          "street": "Telegrafenberg",
          "city": "Potsdam",
          "state": "Brandenburg",
          "postalCode": "14473",
          "country": "https://vocab.geodesy.org/country/DEU"
        }
      ],
      "contactPoint": [
        {
          "name": "Dr. Max Mustermann",
          "email": "max.mustermann@gfz.de",
          "role": "https://vocab.geodesy.org/organization-role/technical"
        }
      ],
      "roles": ["https://vocab.geodesy.org/organization-role/operator"]
    },
    {
      "@id": "network:IGS",
      "@type": "geod:Network",
      "name": "IGS Global GNSS Network",
      "techniqueType": "GNSS",
      "managingDataCenter": "datacenter:GFZ-DC",
      "operationalStatus": "active"
    },
    {
      "@id": "datacenter:GFZ",
      "@type": "geod:DataCenter",
      "name": "GFZ Data Center",
      "country": "vocab:country/DEU",
      "roles": [
        "vocab:data-center-role/archive",
        "vocab:data-center-role/processing",
        "vocab:data-center-role/distribution"
      ],
      "networks": ["network:IGS"],
      "contactPoint": [
        {
          "schema:email": "gnss@gfz.de",
          "schema:telephone": "+49-331-6264-xxx"
        }
      ]
    }
  ]
}
```

# 13. Controlled Vocabularies

Resolvable vocabulary namespaces must be defined for:

```
antenna-model/
cable-model/
constellation/
country/
device-type/
external-clock-model/
geology-type/
license/
manufacturer/
marker-type/
meteorological-sensor-capability/
meteorological-sensor-model/
monument-foundation/
monument-type/
organization-role/
radome-model/
receiver-model/
reference-frame/
soil-type/
station-status/
technique-type/
tectonic-plate/
```

Each concept should resolve to a persistent URI.

Example:

```
https://vocab.geodesy.org/country/DEU
```
