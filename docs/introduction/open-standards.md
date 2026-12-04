# Open Standards

_Build on what exists_

The specifications reuse widely adopted open standards, so users and data centers work with general-purpose tools rather than GNSS-only ones. IGS specifies only what those standards leave open.

```{figure} figures/tools.svg
:name: fig-tools
:class: col-page-right
:alt: Today, RINEX, SP3, SINEX, and IONEX files each need a GNSS-specific parser before analysis. With open standards, product tables are read directly by dataframe libraries, SQL engines, distributed compute, and almost any programming language.
:width: 100%

From a parser per format to tools the wider data community already maintains.
```

## 1. Today

GNSS formats need GNSS-specific tooling at every step: reading, storing, querying, and exchanging. The community writes and maintains that tooling itself, format by format, and every new user, language, or platform starts by finding or writing a parser. Data and metadata also stay inside the GNSS community, because tools from other fields cannot read them.

## 2. The Shift

**General-purpose tools read the data directly.** Product data is stored and exchanged in open columnar formats that a wide range of tools read natively: dataframe libraries such as pandas and Polars, SQL engines such as DuckDB and Trino, distributed compute such as Spark, and libraries for almost every programming language, from Python, R, Julia, and MATLAB to C++, Rust, Go, Java, and JavaScript. Those tools are maintained by communities far larger than ours.

**IGS specifies what the standards leave open.** The standards provide the containers and protocols. IGS provides the GNSS knowledge: the product schemas, the conventions for time and satellites, and the rules every data center follows.

```{figure} figures/building-blocks.svg
:name: fig-building-blocks
:class: col-page-right
:alt: Data builds on Apache Arrow, Parquet, and Iceberg, and IGS specifies product schemas. Web services build on HTTP, and IGS specifies routing, conformance, and versioning.
:width: 100%

What each layer builds on, and what IGS adds.
```

**Beyond GNSS.** Open standards also make GNSS data usable alongside data from other fields, one of the project's charter objectives. The same columnar formats are widely used for scientific and commercial data.

## 3. Specified In

- [Product Schemas](../schemas/README.md)
- [Web Services](../web_services/README.md)
