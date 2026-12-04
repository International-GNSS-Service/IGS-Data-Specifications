# Motivation

## 1. The Mandate

The IGS relies on a diverse and evolving ecosystem of data formats, processing systems, and user communities. As data volumes grow and new technologies emerge, the IGS Pilot Project on Data Architecture was chartered to modernize and harmonize the architecture underneath them: to standardize, future-proof, and streamline how IGS data is produced, exchanged, and used, and to make it accessible to communities beyond our own.

This page describes what to keep from how the IGS works today, where it falls short, and what has changed to make a new approach both necessary and possible.

## 2. What Has Served Us Well

For decades, the IGS has made precise GNSS data and products openly available to anyone. A global network of stations, a common set of formats, and data centers that mirror one another made that possible.

The formats deserve much of the credit. RINEX, SP3, SINEX, ANTEX, IONEX, and their relatives gave the community a shared language, and every GNSS tool in use today reads them. The site log made station metadata public and comparable across networks.

```{important}
Any new architecture must keep what these achieved:
- open access
- shared conventions
- a community that agrees on the conventions
```

## 3. Where It Falls Short

The same choices that made the system work have limits that grow with every new station, signal, and product.

```{figure} figures/today.svg
:name: fig-today
:class: col-page-right
:alt: Stations and analysis centers produce a pile of product-specific files. Data centers mirror the files over FTP, each with its own layout, and nothing checks that they agree. Users need a parser for every format, and must download data to find out whether it holds what they need.
:width: 100%

How IGS data moves today.
```

- **One format per product, one parser per format.** Observations, navigation, orbits, clocks, biases, antenna calibrations, coordinates, ionosphere, and troposphere each have their own file format, conventions, and edge cases. Every user writes, or depends on, a parser for each. _See [Canonical Schemas](canonical-schemas.md)._
- **Formats as specifications.** A file format defines content and layout together, and leaves room for interpretation. Two tools can read the same file differently. _See [Canonical Schemas](canonical-schemas.md)._
- **Files as the unit of everything.** Data is packaged, named, mirrored, and found as daily or hourly files. A question about one signal, one satellite, or one parameter starts with downloading and parsing whole files. _See [Canonical Schemas](canonical-schemas.md)._
- **Discovery by downloading.** A file listing says that a file exists, not what is in it or whether it is fit for a purpose. _See [Discovery](discovery.md)._
- **Agreement assumed, not verified.** Mirrors copy files. Beyond file-level checks, nothing confirms that two data centers hold the same content. _See [Federation](federation.md)._

## 4. What Has Changed

- **Scale.** More stations, more constellations and signals, higher rates, and lower latency multiply the cost of every file-based step.
- **New products and users.** Real-time positioning, high-rate positions, and ionosphere and troposphere monitoring need products the current formats were not designed for, and serve communities outside geodesy.
- **Technology.** Columnar formats, open table formats, object storage, message brokers, and modern query engines are mature and widely adopted. Users can bring computation to the data instead of downloading it.
- **Expectations.** Reproducibility, provenance, and machine-readable metadata are now expected of scientific data.

The [Overview](overview.md) describes where these lead.
