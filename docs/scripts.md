# Project scripts

This document summarizes the small utility scripts in the `scripts/` folder: what they do, how to run them, and any important notes or dependencies.

## `scripts/download_pbf.py`

- **Purpose:** Download a .osm.pbf file from a URL with resume support and simple progress reporting.
- **Dependencies:** Python stdlib; `requests` if available (faster streaming).
- **Default output directory:** `data/maps/`
- **Usage:**

```bash
python scripts/download_pbf.py URL
python scripts/download_pbf.py URL --output data/maps --name region.osm.pbf
python scripts/download_pbf.py URL --output data/maps/ --overwrite
```

- **Notes:** Creates the output directory if missing. Will resume a partial download if the server supports HTTP `Range` requests and a `.part` temp file exists.

---

## `scripts/extract_boundary.py`

- **Purpose:** Extract an administrative boundary (by name) from a local PBF and write a GeoJSON.
- **Dependencies:** `pyrosm`, `geopandas`, `pandas`, `shapely` (these are in `requirements.txt`).
- **Behavior:**
  - Reads boundaries using `pyrosm.OSM.get_boundaries()`.
  - Filters features with a `name` and numeric `admin_level`.
  - Matches by name (case-insensitive exact match; falls back to substring matching).
  - Filters to the requested `admin_level` (default 8) and unions geometries for the matched name.
- **Usage:**

```bash
python scripts/extract_boundary.py --pbf data/maps/kentucky-latest.osm.pbf --name "Somerset" --out data/somerset_boundary.geojson
# print GeoJSON to stdout
python scripts/extract_boundary.py --pbf data/maps/kentucky-latest.osm.pbf --name "Somerset"
```

- **Notes:** Returns a single-feature GeoJSON in EPSG:4326. If no exact name match, substring matching is attempted. If you expect multiple administrative levels with the same name, pass `--admin` to select the correct level.

---

## `scripts/check_boundaries.py`

- **Purpose:** Quick interactive/one-off script to read boundaries from a PBF and write a few example GeoJSONs into `data/boundaries/`.
- **Dependencies:** `pyrosm`, `geopandas` (implicitly if output uses `to_file`).
- **Usage:**

```bash
# run interactively (script uses a hard-coded pbf path and target list)
python scripts/check_boundaries.py
```

- **Notes:** This is an example script (hard-coded `pbf_file` and `targets`). Use it as a template or convert to a CLI like `extract_boundary.py`.

---

## `scripts/filter_pbf.py`

- **Purpose:** Filter a large PBF by a GeoJSON boundary using `osmium extract`.
- **Dependencies:** `osmium-tool` (external command-line tool), Python stdlib (`subprocess`), and logging.
- **Usage:**

```bash
python scripts/filter_pbf.py --input data/maps/kentucky-latest.osm.pbf --boundary data/somerset_boundary.geojson --output data/kentucky_somerset.osm.pbf
```

- **Notes:** The script runs the `osmium` executable. Ensure `osmium` is installed and on PATH. It uses `--overwrite` when invoking `osmium extract`.

---

## Common workflow example

1. Download a PBF for your region:

```bash
python scripts/download_pbf.py https://download.geofabrik.de/north-america/us/kentucky-latest.osm.pbf
```

2. Extract boundary for a district (e.g., Somerset):

```bash
python scripts/extract_boundary.py --pbf data/maps/kentucky-latest.osm.pbf --name Somerset --out data/boundaries/somerset.geojson
```

3. Filter the PBF to the district using `osmium` via `filter_pbf.py`:

```bash
python scripts/filter_pbf.py --input data/maps/kentucky-latest.osm.pbf --boundary data/boundaries/somerset.geojson --output data/maps/kentucky_somerset.osm.pbf
```

4. (Optional) Use `check_boundaries.py` as a quick validation tool or example for batch extraction.

---

If you'd like, I can:

- Add CLI flags to `check_boundaries.py` to make it non-hardcoded.
- Add tests or a small README snippet referencing `docs/scripts.md`.
