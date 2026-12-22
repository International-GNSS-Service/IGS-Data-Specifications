# Conventions

This section defines cross-cutting conventions shared by product schemas, web services, and protocols in this specification. Schemas and APIs reference these pages rather than redefining the same rules locally.

| Convention                                        | Scope                                                                                      |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [Field Naming](field-naming.md)                   | Column naming, unit suffixes, compound-unit grammar, and nested struct rules.              |
| [Satellite Identifiers](satellite-identifiers.md) | Canonical `constellation` and `satellite` identifiers, and normalization from RINEX SVIDs. |
| [Signal Identifiers](signal-identifiers.md)       | Canonical `signal` codes, carrier frequencies, and FDMA channel parameters.                |
| [Time Representation](time-representation.md)     | Time-scale suffixes, timezone-awareness storage rules, and sub-unit remainder pattern.     |
| [Vendor Identifiers](vendor-identifiers.md)       | Vendor tokens and reserved prefixes for vendor-defined extensions.                         |
