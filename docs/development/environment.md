# Development environment

The canonical environment and dependency manager is uv. Project metadata belongs in `pyproject.toml`; the resolved dependency lock belongs in `uv.lock`. Runtime, development, test, and build dependencies are classified separately.

The supported CPython matrix follows the canonical Master Policy: minimum 3.13, every supported stable feature series, and the latest stable release. Do not claim compatibility until each required interpreter and Windows combination has evidence.
