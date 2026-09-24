# IGS Data and Service Specifications

This repository contains schema definitions, curated resources, and service specifications for working with GNSS (Global Navigation Satellite System) data exchange formats. It aims to support interoperable data access, validation, and discovery across GNSS data providers and software ecosystems.

The project provides:

- [Schema](./docs/schemas/) definitions for common GNSS exchange formats
- Curated lists of useful [software packages](./docs/software/) for GNSS processing and data handling
- [API specifications](./docs/web_services/) for GNSS data services (station, availability, observations) including an OpenAPI specification generated with FastAPI for standardized service interfaces
- A [documentation site](./docs/) built with Jupyter Book, published from the `docs/` directory

## Documentation

Specification content lives in [`docs/`](./docs/). To preview the site locally:

```bash
pip install -r docs/requirements-docs.txt
cd docs
# start dev server bound to localhost
HOST=127.0.0.1 jupyter book start
```

See [docs/CONTRIBUTING.md](./docs/CONTRIBUTING.md) for the full build workflow, repository layout, and contribution guidelines.

## Goals

This repository aims to:

- Provide standardized schemas for GNSS data exchange
- Enable interoperable GNSS web services
- Support API-first infrastructure for geodetic data
- Document useful tools in the GNSS ecosystem
- Facilitate machine-readable service descriptions via OpenAPI

## Contributing

Contributions are welcome. You can help by:

- Adding new schema definitions
- Improving API specifications
- Expanding curated software lists
- Documenting GNSS services

Please open an issue or submit a pull request.

## License

This project is licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

You are free to:

- **Share** — copy and redistribute the material in any medium or format
- **Adapt** — remix, transform, and build upon the material for any purpose, even commercially

Under the following terms:

- **Attribution** — You must give appropriate credit, provide a link to the license, and indicate if changes were made. 
You may do so in any reasonable manner, but not in any way that suggests the licensor endorses you or your use.
