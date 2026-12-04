# Canonical Schemas

_Data, not files_

Every product is defined by a strict, typed schema. File formats and web service responses are ways to carry it.

```{figure} figures/schemas-fan.svg
:name: fig-schemas-fan
:class: col-page-right
:alt: Today's formats, such as RINEX, receiver formats, SP3, and SINEX, feed into one canonical schema per product, which is served as tables, web service responses, and legacy files.
:width: 100%

Many formats in, one schema, many encodings out. A legacy format appears on both sides: it can be read in and written back out.
```

## 1. Today

Each IGS product is defined by its file format: RINEX for observations and navigation, SP3 for orbits, RINEX clock for clocks, SINEX for coordinates, Bias-SINEX, ANTEX, IONEX, SINEX_TRO. A format specifies content and layout together, so changing one means changing the other, and every tool that reads it.

Each format also has its own conventions for time, satellite identifiers, units, and missing values, and leaves room for interpretation. Two tools can read the same file and disagree. Analysis starts with parsing text, and a question about one parameter over a year means reading a year of files.

## 2. The Shift

**Each product has a schema.** The schema names every field and gives its type, its units, and what a missing value means. It does not depend on how the data is stored or sent.

**Data is rows in tables.** Rows can be filtered by station, satellite, signal, or time, and queried where they are stored, without parsing or downloading whole files.

**Encodings are interchangeable.** A table, a web service response, and a legacy file are encodings of the same content. A RINEX observation file and a table of observation rows hold the same observations; an SP3 file and a table of orbit rows hold the same orbits. Legacy formats remain available to anyone who needs them.

**Every product is reached the same way.** One URL pattern serves every product and version, each with the same supplementary aspects, such as availability.

## 3. Shared Conventions

Some rules apply to every product, so they are defined once:

- **Time scales.** Each product states its time scale. Observations use GPS Time, so leap seconds never interrupt a series.
- **Satellite identifiers.** Every product identifies a satellite the same way: a constellation and a number within it. New constellations are added to one table.
- **Missing values and units.** Missing, invalid, and zero are distinct, and every value has stated units.
- **Extensions and versions.** Data centers and vendors add their own fields in a reserved namespace without breaking anyone. Breaking changes require a new major version, so nothing changes silently.

## 4. Examples

**Observations** are one row per epoch, satellite, and signal. A RINEX observation record packs many satellites and signals into lines of fixed-width text; the same content becomes a handful of typed rows.

```{figure} figures/schemas-rows.svg
:name: fig-schemas-rows
:class: col-page-right
:alt: A RINEX observation epoch with two satellites, beside the same observations as rows with a station ID, epoch, constellation, satellite, signal, code, phase, Doppler, and SNR. A signal that has no Doppler or SNR has empty values.
:width: 100%

One RINEX epoch as rows. Each row is one signal of one satellite. A value the receiver did not report is null, not blank or zero.
```

## 5. Specified In

- [Product Schemas](../schemas/README.md)
- [Conventions](../conventions/README.md)
- [Web Services: Routing](../web_services/routing.md)
