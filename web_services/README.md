# GNSS API (FastAPI Skeleton)

A lightweight **FastAPI skeleton** for serving **GNSS station metadata, data availability, and observations**.

This project provides a structured starting point for building GNSS data services, including REST endpoints, modular routing, and extensible data access layers.

Typical use cases include:

- GNSS data portals
- Scientific data services
- Station metadata APIs
- Observation access for positioning or geodetic analysis

---

# Features

- ⚡ Built with **FastAPI**
- 📡 GNSS-specific API structure
- 🧩 Modular routers for endpoints
- 📄 Automatic OpenAPI / Swagger documentation
- 🧪 Ready for testing and extension
- 🗂 Clear separation between **API**, **models**, and **data access**

---

# API Overview

The API exposes three main resource groups:

| Resource | Description |
|--------|-------------|
| `/stations` | GNSS station metadata |
| `/availability` | Data availability per station and time range |
| `/observations` | GNSS observation records |

Interactive documentation is available at:

## Installation

The easiest way to get started is using Docker.

```
docker-compose up -d
```

## Check the GUI

```
http://localhost:8000/docs
```
