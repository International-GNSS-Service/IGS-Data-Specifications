# GNSS Station Metadata Specification

**Version:** 0.1.0

**Domain:** Metadata Access

## 1. Concept & Purpose

This specification defines a GNSS/Geodetic metadata model compliant with OGC standards (SensorML 2.0 and O&M) using JSON-LD. It integrates historical GeodesyML complexities with a modern linked-data approach, supporting:

- Multi-technique geodetic sites (GNSS, VLBI, SLR, DORIS)
- Device deployments and configurations
- Stable station identifiers with agency ownership history
- Local tie vectors between techniques

## 2. Conceptual Model

```
GGOS Site Registry
        │
        │ references
        ▼

GNSS Registry (IGS)
VLBI Registry (IVS)
SLR Registry (ILRS)
DORIS Registry (IDS)
```


```
GeodeticSite
   ├── hasGeometry → Polygon
   ├── hostsMonument → Monument
   ├── hostsTechnique → TechniqueStation
   └── managedBy → Organization

TechniqueStation
   ├── locatedAt → GeodeticSite
   ├── geodeticCoordinates → {lat, lon, height}
   ├── cartesianCoordinates → {x, y, z, referenceFrame, validTime}[]
   ├── usesMarker → Marker
   ├── hasDeployment → Deployment[]
   ├── operatedBy → Organization
   └── previousAgencies → Organization[]

Monument
   ├── locatedAt → GeodeticSite
   ├── hasGeometry → Geometry
   └── hasMarker → Marker[]

Marker
   ├── locatedAt → Monument
   ├── hasGeometry → Geometry
   └── vectorToAntenna → Vector3D

Deployment
   ├── deploys → Device[]
   ├── locatedAt → TechniqueStation
   ├── connectedTo → Device[]
   └── validTime → TimeInterval

Device
   ├── manufacturer → Manufacturer
   ├── connectedTo → Device[]
   ├── pid → string/URI
   ├── deploymentTime → TimeInterval
   └── deviceType → enum

Antenna : Device
   ├── markerVector → Vector3D
   ├── alignmentTrueN → float
   ├── referencePoint → Marker
   └── connectedTo → Device[] (radome, cables)

Cable : Device
   ├── type → string
   └── length → float

Receiver : Device
   ├── firmwareVersion → string
   ├── supportedConstellations → enum[]
   ├── connectedTo → Device (Antenna)
   ├── elevationCutoffSetting → float
   └── temperatureStabilization → {target, range}

ExternalClock : Device
   ├── frequencyStandard → string
   ├── accuracy → {value, unit}
   └── connectedTo → Device[] (Receiver)

MeteorologicalSensor : Device
   ├── capabilities → enum[]
   ├── accuracy → map(capability → {value, unit})
   └── referencePoint → Marker

LocalTie
   ├── fromMarker → Marker
   ├── toMarker → Marker
   ├── hasVector → Vector3D
   └── measuredBy → Organization

ObservationSession
   ├── madeBySensor → Device[]
   ├── observes → TechniqueStation
   ├── resultTime → TimeInterval
   ├── doi → string[]
   └── license → string[]

Organization
   ├── name → string
   ├── identifier → URI
   ├── country → string
   ├── contactPoint → Contact
   └── roles → enum[]
```

## 3. Entity-Relationship Model

### 3.1 GeodeticSite

| Attribute      | Type                                        | Cardinality | Notes                                               |
| -------------- | ------------------------------------------- | ----------- | --------------------------------------------------- |
| siteID         | string                                      | 1           | Unique site identifier                              |
| name           | string                                      | 1           | Human-readable name                                 |
| geometry       | Polygon (array of {lat: float, lon: float}) | 1           | Polygon outlining the site boundary                 |
| city           | string                                      | 1           | Nearest city                                        |
| state          | string                                      | 0..1        | Administrative region                               |
| country        | URI (CodeList: Country)                     | 1           | ISO country code                                    |
| tectonicPlate  | URI (CodeList: TectonicPlate)               | 0..1        | Geological plate (e.g., North American Plate)       |
| geologicalType | enum/string                                 | 0..1        | Bedrock, sediment, volcanic, artificial, etc.       |
| soilType       | string                                      | 0..1        | Soil classification (optional)                      |
| notes          | string                                      | 0..1        | Historical or descriptive notes about the site      |
| managedBy      | Organization                                | 1           | Agency responsible for the site                     |
| hostsMonument  | Monument[]                                  | 0..*        | Monuments at the site (pillars, domes, buildings)   |
| hostsTechnique | TechniqueStation[]                          | 0..*        | GNSS, SLR, VLBI, DORIS stations hosted at this site |


### 3.2 TechniqueStation

| Attribute            | Type                                                                              | Cardinality | Notes                                                              |
| -------------------- | --------------------------------------------------------------------------------- | ----------- | ------------------------------------------------------------------ |
| stationID            | string (UUID / persistent code)                                                   | 1           | Unique station identifier for internal use or data partitioning    |
| domesNumber          | string                                                                            | 0..1        | Official DOMES number assigned to the station                      |
| igsCode              | string (9-character)                                                              | 0..1        | Nine-character IGS station code                                    |
| locatedAt            | GeodeticSite                                                                      | 1           | Parent site reference                                              |
| geodeticCoordinates  | {lat: float, lon: float, height: float}                                           | 1           | Latitude, longitude, ellipsoidal height                            |
| cartesianCoordinates | {x: float, y: float, z: float, referenceFrame: string, validTime: TimeInterval}[] | 0..*        | XYZ coordinates in one or more reference frames over time          |
| usesMarker           | Marker                                                                            | 1           | Physical markers the station relies on                             |
| operatedBy           | Organization                                                                      | 1           | Agency operating the station                                       |
| hasDeployment        | Deployment[]                                                                      | 0..*        | Active or historical device deployments                            |
| previousAgencies     | Organization[]                                                                    | 0..*        | Agencies that managed the station in the past                      |
| notes                | string                                                                            | 0..1        | Additional remarks, e.g., special conditions or historical changes |


### 3.3 Monument & Marker

| Attribute      | Type         | Cardinality | Notes                                    |
| -------------- | ------------ | ----------- | ---------------------------------------- |
| monumentID     | string       | 1           | Unique monument identifier               |
| name           | string       | 0..1        | Optional human-readable name             |
| geometry       | Geometry     | 1           | Approximate 3D coordinates               |
| locatedAt      | GeodeticSite | 1           | Parent site reference                    |
| type           | enum         | 1           | Pillar, dome, building, artificial, etc. |
| foundationType | string       | 0..1        | Concrete, rock, steel, etc.              |
| notes          | string       | 0..1        | Historical info, construction, changes   |


| Attribute       | Type     | Cardinality | Notes                                                        |
| --------------- | -------- | ----------- | ------------------------------------------------------------ |
| markerID        | string   | 1           | Unique marker identifier                                     |
| name            | string   | 0..1        | Human-readable name                                          |
| geometry        | Geometry | 1           | Coordinates relative to monument or absolute                 |
| locatedAt       | Monument | 1           | Reference to monument                                        |
| type            | enum     | 1           | Antenna mount, GNSS pillar, tide gauge, etc.                 |
| vectorToAntenna | Vector3D | 0..1        | Offset from monument reference point to antenna phase center |
| notes           | string   | 0..1        | Additional remarks, offsets, historical changes              |


### 3.4 Manufacturer

| Attribute      | Type                    | Cardinality | Notes                                                   |
| -------------- | ----------------------- | ----------- | ------------------------------------------------------- |
| manufacturerID | string (UUID / URI)     | 1           | Unique identifier for the manufacturer                  |
| name           | string                  | 1           | Full manufacturer name                                  |
| country        | URI (CodeList: Country) | 0..1        | Country of origin / headquarters                        |
| website        | URI                     | 0..1        | Official manufacturer website                           |
| contactPoint   | Contact                 | 0..*        | Email / phone / contact person                          |
| produces       | DeviceType[]            | 0..*        | List of device types produced (Antenna, Receiver, etc.) |

### 3.5 Device

| Attribute      | Type                                          | Cardinality | Notes                                                              |
| -------------- | ----------------------------------------------| ----------- | ------------------------------------------------------------------ |
| deviceID       | string (UUID / stable ID)                     | 1           | Unique internal device identifier                                  |
| pid            | string / URI                                  | 0..1        | Persistent identifier (DOI, Handle, ARK, etc.) for FAIR compliance |
| deviceType     | enum (Antenna, Receiver, ExternalClock, etc.) | 1           | Generic device type                                                |
| manufacturer   | Manufacturer                                  | 1           | Vendor name                                                        |
| model          | URI (CodeList: DeviceModel)                   | 1           | Device model                                                       |
| serialNumber   | string                                        | 0..1        | Manufacturer serial number                                         |
| deploymentTime | TimeInterval                                  | 1           | Operational time period                                            |
| operatedBy     | Organization                                  | 1           | Agency responsible for device                                      |
| connectedTo    | Device[]                                      | 0..*        | Links to other devices (radome, clock, etc.)                       |

**Antenna**

| Attribute      | Type                    | Cardinality | Notes                                                                  |
| -------------- | ----------------------- | ----------- | ---------------------------------------------------------------------- |
| markerVector   | Vector3D                | 1           | XYZ vector from antenna phase center to marker                         |
| alignmentTrueN | float                   | 1           | Alignment from True North                                              |
| referencePoint | Marker                  | 1           | Marker at which antenna is installed                                   |
| connectedTo    | Device (Cable, Radome)  | 1..*        | Attached radome and cables as a seperate device                        |

**Cable**

| Attribute   | Type             | Cardinality | Notes                                          |
| ----------- | ---------------- | ----------- | ---------------------------------------------- |
| type        | string           | 1           | Cable type (e.g., RF, fiber, power)            |
| length      | float            | 1           | Cable length in meters                         |
| connectedTo | Device (Antenna) | 1           | Antenna the cable is connected to              |

**Radome**

| Attribute        | Type             | Cardinality | Notes                              |
| ---------------- | ---------------- | ----------- | ---------------------------------- |
| material         | string           | 1           | Radome material (e.g., fiberglass) |
| connectedTo      | Device (Antenna) | 1           | Antenna the radome protects        |

**Receiver**

| Attribute                | Type                            | Cardinality | Notes                                                    |
| ------------------------ | ------------------------------- | ----------- | -------------------------------------------------------- |
| firmwareVersion          | string                          | 0..1        | FW version                                               |
| supportedConstellations  | URI[] (CodeList: Constellation) | 1..*        | GNSS constellations supported                            |
| connectedTo              | Device (Antenna)                | 1           | Antenna this receiver is using                           |
| elevationCutoffSetting   | float                           | 0..1        | Minimum elevation angle (degrees) for satellite tracking |
| temperatureStabilization | {target: float, range: float}   | 0..1        | Target temperature (°C) and allowed variation (±°C)      |

**ExternalClock**

| Attribute         | Type                         | Cardinality | Notes                                  |
| ----------------- | ---------------------------- | ----------- | -------------------------------------- |
| frequencyStandard | string                       | 1           | e.g., rubidium, cesium, H-Maser        |
| accuracy          | {value: float, unit: string} | 0..1        | Accuracy of the clock, e.g., 1e-12 s/s |
| connectedTo       | Device (Receiver)            | 0..*        | Receivers synchronized to this clock   |

**MeteorologicalSensor**

| Attribute      | Type                                           | Cardinality | Notes                                                                    |
| -------------- | ---------------------------------------------- | ----------- | ------------------------------------------------------------------------ |
| capabilities   | enum[]                                         | 1..*        | temp, pressure, humidity, wind, etc.                                     |
| accuracy       | map(capability → {value: float, unit: string}) | 1           | Accuracy for each measurement type, e.g., {temp: {value:0.1, unit:"°C"}} |
| referencePoint | Marker                                         | 1           | Physical installation location                                           |


### 3.6 Deployment

| Attribute    | Type             | Cardinality | Notes                            |
| ------------ | ---------------- | ----------- | -------------------------------- |
| deploymentID | string           | 1           | Unique deployment instance       |
| deploys      | Device           | 1..*        | Devices being deployed           |
| locatedAt    | TechniqueStation | 1           | Station hosting the devices      |
| connectedTo  | Device[]         | 0..*        | Connections to other devices     |
| validTime    | TimeInterval     | 1           | Period when deployment is active |


### 3.7 LocalTie

| Attribute  | Type         | Cardinality | Notes                         |
| ---------- | ------------ | ----------- | ----------------------------- |
| fromMarker | Marker       | 1           | Starting marker               |
| toMarker   | Marker       | 1           | Target marker                 |
| hasVector  | Vector3D     | 1           | XYZ vector between markers    |
| measuredAt | TimeInstant  | 1           | Epoch of survey               |
| surveyedBy | Organization | 1           | Agency performing measurement |


### 3.8 ObservationSession

| Attribute    | Type             | Cardinality | Notes                                                                |
| ------------ | ---------------- | ----------- | -------------------------------------------------------------------- |
| sessionID    | string           | 1           | Unique observation session identifier                                |
| madeBySensor | Device[]         | 1..*        | Devices recording observations                                       |
| observes     | TechniqueStation | 1           | Station being observed                                               |
| resultTime   | TimeInterval     | 1           | Time range covered by session                                        |
| doi          | string[]         | 0..*        | Digital Object Identifier(s) for the session data                    |
| license      | string[]         | 0..*        | License(s) under which session data is published (e.g., CC-BY-4.0)   |


### 3.9 Organization

| Attribute    | Type                               | Cardinality | Notes                                   |
| ------------ | ---------------------------------- | ----------- | --------------------------------------- |
| name         | string                             | 1           | Organization name                       |
| identifier   | URI (ROR / custom)                 | 1           | Persistent identifier                   |
| country      | URI (CodeList: Country)            | 1           | ISO country code                        |
| contactPoint | Contact                            | 0..*        | Email/phone/contact person              |
| memberOf     | Organization                       | 0..1        | Parent organization if applicable       |
| roles        | enum[] (operator, owner, surveyor) | 0..*        | Roles in site/station/device management |


## Appendix A: Example GNSS Station POTS00DEU

``` json
{
  "@context": {
    "geo": "http://www.opengis.net/ont/geosparql#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "dcat": "http://www.w3.org/ns/dcat#",

    "country": "https://vocab.geodesy.org/country/",
    "plate": "https://vocab.geodesy.org/tectonic-plate/",
    "geoType": "https://vocab.geodesy.org/geology-type/",
    "soil": "https://vocab.geodesy.org/soil-type/",

    "monType": "https://vocab.geodesy.org/monument-type/",
    "markerType": "https://vocab.geodesy.org/marker-type/",

    "device": "https://vocab.geodesy.org/device-type/",
    "antenna": "https://vocab.geodesy.org/antenna-model/",
    "receiver": "https://vocab.geodesy.org/receiver-model/",
    "radome": "https://vocab.geodesy.org/radome-model/",
    "cableType": "https://vocab.geodesy.org/cable-type/",

    "constellation": "https://vocab.geodesy.org/constellation/",
    "referenceFrame": "https://vocab.geodesy.org/reference-frame/",
    "role": "https://vocab.geodesy.org/organization-role/",
    "manufacturer": "https://vocab.geodesy.org/manufacturer/"
  },

  "@type": "GeodeticSite",
  "siteID": "site-pots-uuid",
  "name": "Potsdam Campus Albert Einstein",

  "geometry": [
    {"lat": 50.0123, "lon": 8.7890},
    {"lat": 50.0128, "lon": 8.7890},
    {"lat": 50.0128, "lon": 8.7895},
    {"lat": 50.0123, "lon": 8.7895}
  ],

  "city": "Potsdam",
  "state": "Brandenburg",
  "country": "country:DEU",
  "tectonicPlate": "plate:EURASIAN",
  "geologicalType": "geoType:bedrock",
  "soilType": "soil:rocky",
  "notes": "",

  "managedBy": {
    "@type": "Organization",
    "name": "GFZ Helmholtz Centre for Geosciences",
    "identifier": "https://ror.org/04z8jg394",
    "country": "country:DEU",
    "roles": ["role:operator"]
  },

  "hostsMonument": [
    {
      "@type": "Monument",
      "monumentID": "monument-pots-uuid",
      "name": "Main GNSS Pillar",
      "geometry": {"x": 0, "y": 0, "z": 0},
      "type": "monType:pillar",
      "locatedAt": "site-pots-uuid"
    }
  ],

  "hostsTechnique": [
    {
      "@type": "TechniqueStation",
      "stationID": "pots-gnss-uuid",
      "domesNumber": "12345M001",
      "igsCode": "POTS00DEU",
      "locatedAt": "site-pots-uuid",

      "geodeticCoordinates": {
        "lat": 50.0125,
        "lon": 8.78925,
        "height": 120.5
      },

      "cartesianCoordinates": [
        {
          "x": 3875000.123,
          "y": 138500.456,
          "z": 5030000.789,
          "referenceFrame": "referenceFrame:ITRF2020",
          "validTime": {"start": "2020-01-01T00:00:00Z"}
        }
      ],

      "usesMarker": {
        "@type": "Marker",
        "markerID": "marker-pots-uuid",
        "name": "GNSS Pillar Marker",
        "geometry": {"x": 0, "y": 0, "z": 0},
        "locatedAt": "monument-pots-uuid",
        "type": "markerType:gnss-antenna-mount"
      },

      "operatedBy": {
        "@type": "Organization",
        "name": "GFZ Helmholtz Centre for Geosciences",
        "identifier": "https://ror.org/04z8jg394",
        "country": "country:DEU",
        "roles": ["role:operator"]
      },

      "hasDeployment": [
        {
          "@type": "Deployment",
          "deploymentID": "deploy-pots-antenna-uuid",

          "deploys": [

            {
              "@type": "Device",
              "deviceID": "antenna-pots-uuid",
              "deviceType": "device:antenna",
              "manufacturer": "manufacturer:leica",
              "model": "antenna:LEIAR25",
              "serialNumber": "123456",

              "deploymentTime": {"start": "2020-01-01T00:00:00Z"},

              "markerVector": {"x": 0.0, "y": 0.0, "z": 2.0},
              "referencePoint": {"markerID": "marker-pots-uuid"},

              "connectedTo": [
                {"deviceID": "radome-pots-uuid"},
                {"deviceID": "cable-pots-uuid"}
              ]
            },

            {
              "@type": "Device",
              "deviceID": "radome-pots-uuid",
              "deviceType": "device:radome",
              "manufacturer": "manufacturer:leica",
              "model": "radome:LEIT",
              "connectedTo": {"deviceID": "antenna-pots-uuid"},
              "deploymentTime": {"start": "2020-01-01T00:00:00Z"}
            },

            {
              "@type": "Device",
              "deviceID": "cable-pots-uuid",
              "deviceType": "device:cable",
              "deploymentTime": {"start": "2020-01-01T00:00:00Z"},
              "type": "cableType:rf",
              "length": 10.0
            },

            {
              "@type": "Device",
              "deviceID": "receiver-pots-uuid",
              "deviceType": "device:receiver",
              "manufacturer": "manufacturer:leica",
              "model": "receiver:LEICA-GR50",

              "firmwareVersion": "v2.1.0",

              "supportedConstellations": [
                "constellation:GPS",
                "constellation:GLO",
                "constellation:GAL"
              ],

              "connectedTo": {"deviceID": "antenna-pots-uuid"},
              "elevationCutoffSetting": 0.0,
              "deploymentTime": {"start": "2020-01-01T00:00:00Z"},

              "temperatureStabilization": {
                "target": 20.0,
                "range": 2.0
              }
            }

          ],

          "locatedAt": "pots-gnss-uuid",
          "validTime": {"start": "2020-01-01T00:00:00Z"}
        }
      ],

      "previousAgencies": [],
      "notes": ""
    }
  ]
}
```


## Apendix B: Controlled Vocabulary

A controlled vocabulary needs to be created for the following entries:

- country/
- tectonic-plate/
- geology-type/
- soil-type/
- monument-type/
- marker-type/
- device-type/
- antenna-model/
- receiver-model/
- radome-model/
- external-clock-model/
- meteorological-sensor-model/
- manufacturer/
- constellation/
- reference-frame/
- organization-role/

This allows us to resolve every controlled concept.
