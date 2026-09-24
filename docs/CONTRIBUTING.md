# Contributing to the Documentation

The published specification site is built from this directory using [Jupyter Book 2](https://jupyterbook.org/) (MyST). The site landing page is [README.md](README.md); this file covers the local build workflow for contributors.

## Prerequisites

- Python 3.10+
- A virtual environment (recommended)

## Setup

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r docs/requirements-docs.txt
```

## Preview locally

Run the development server from `docs/` (where `myst.yml` lives):

```bash
cd docs
jupyter book start
```

The server reloads when you edit Markdown files or `myst.yml`.

## Build static HTML

```bash
cd docs
jupyter book build --html
```

Built output is written to `docs/_build/`.

## Repository layout

| Path | Purpose |
| --- | --- |
| `myst.yml` | Site configuration and table of contents |
| `README.md` | Site landing page |
| `schemas/` | Product schema specifications |
| `web_services/` | API endpoint specifications |
| `requirements-docs.txt` | Python dependencies for building the site |

## Adding or changing content

1. Add or edit Markdown under `docs/`.
2. Register new pages in `myst.yml` under `project.toc`.
3. Preview with `jupyter book start` before opening a pull request.

When documenting API endpoints, keep the specifications here aligned with the reference implementation under `../web_services/`.
