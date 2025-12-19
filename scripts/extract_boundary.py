#!/usr/bin/env python3
"""Extract district boundary from a PBF and output GeoJSON.

Usage:
  python scripts/extract_boundary.py --pbf PATH --name "District Name" [--admin 8] [--out file.geojson]

The script uses `pyrosm` to read boundaries, filters by `admin_level` and `name`, unions
parts if needed, and writes a single-feature GeoJSON (EPSG:4326).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from pyrosm import OSM
import geopandas as gpd
from shapely.ops import unary_union


def get_district_boundaries(pbf_file: str) -> gpd.GeoDataFrame:
    osm = OSM(pbf_file)
    boundaries = osm.get_boundaries()

    if boundaries is None or boundaries.empty:
        return gpd.GeoDataFrame(columns=["name", "admin_level", "geometry"], crs="EPSG:4326")

    boundaries_filtered = boundaries[
        (boundaries["name"].notna()) &
        (pd.to_numeric(boundaries["admin_level"], errors='coerce').notna())
    ].copy()
    boundaries_filtered["admin_level"] = (
        boundaries_filtered["admin_level"].astype(int)
    )
    return boundaries_filtered.set_index("name")


def extract_by_name(boundaries: gpd.GeoDataFrame, name: str, admin_level: int = 8) -> gpd.GeoDataFrame | None:
    if boundaries.empty:
        return None

    # case-insensitive match on index (name)
    matches = [n for n in boundaries.index.unique() if str(n).strip().lower() == name.strip().lower()]
    if not matches:
        # try substring matching
        matches = [n for n in boundaries.index.unique() if name.strip().lower() in str(n).strip().lower()]

    if not matches:
        return None

    # collect rows for matches and admin_level
    rows = boundaries.loc[matches]
    if isinstance(rows, gpd.GeoDataFrame):
        df = rows
    else:
        # single match returns Series; convert to DataFrame
        df = gpd.GeoDataFrame([rows], columns=boundaries.columns)

    df = df[df["admin_level"] == int(admin_level)]
    if df.empty:
        return None

    # union geometries for this district
    union_poly = unary_union(df.geometry.values)
    out_gdf = gpd.GeoDataFrame({'name': [matches[0]], 'geometry': [union_poly]}, crs="EPSG:4326")
    return out_gdf.set_index('name')


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Extract district boundary from PBF")
    p.add_argument('--pbf', required=True, help='Path to .osm.pbf file')
    p.add_argument('--name', required=True, help='District name to search for')
    p.add_argument('--admin', type=int, default=8, help='admin_level to filter (default 8)')
    p.add_argument('--out', help='Output GeoJSON file (defaults to stdout)')
    args = p.parse_args(argv)

    pbf = Path(args.pbf)
    if not pbf.exists():
        print(f'PBF file not found: {pbf}', file=sys.stderr)
        return 2

    boundaries = get_district_boundaries(str(pbf))
    result = extract_by_name(boundaries, args.name, admin_level=args.admin)

    if result is None or result.empty:
        print(f'No boundary found for "{args.name}" at admin_level {args.admin}', file=sys.stderr)
        return 1

    # ensure EPSG:4326
    result = result.to_crs("EPSG:4326")

    if args.out:
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        result.reset_index().to_file(outp, driver='GeoJSON')
        print(f'Wrote GeoJSON to {outp}')
    else:
        # print GeoJSON to stdout
        print(result.reset_index().to_json())

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
