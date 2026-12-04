# Adoption

Nothing in this architecture requires everyone to change at once. Data centers, analysis centers, and users can each adopt it at their own pace, one product at a time, while existing workflows keep working.

```{figure} figures/coexistence.svg
:name: fig-coexistence
:class: col-page-right
:alt: A data center ingests RINEX files, RTCM streams, and other product files. Inside, it keeps canonical tables and their availability. It serves RINEX and other legacy files for existing tools, and tables and web services for new tools.
:width: 100%

Legacy formats in and out at the edges, canonical data in the middle. Both ends keep working throughout.
```

## 1. What Stays the Same

- **Legacy formats remain available.** RINEX, SP3, SINEX, and the other formats can be requested from the same services, for as long as the community needs them. Any decision to retire a format rests with IGS governance, not with this project.
- **Roles stay.** Data centers and analysis centers keep their responsibilities in the IGS.

## 2. One Product at a Time

Observations come first, because every other product depends on them. Other products follow as their schemas are specified. A data center can serve canonical observations while every other product it holds is still served as files, and that is a supported state, not a partial failure.

## 3. By Role

**Data centers** can keep ingesting what they ingest today. The first steps are to serve one product as canonical tables, publish its availability, and compare holdings with peers. Legacy outputs continue alongside.

**Analysis centers** can keep reading RINEX, or read canonical tables directly with general-purpose tools. As schemas for their products are specified, they can publish in them.

**Data users** can keep requesting the formats they use today from the same services, and adopt tables and availability when they see a benefit. Existing scripts keep working until their owners choose to change them.
