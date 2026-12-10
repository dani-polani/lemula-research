#!/usr/bin/env python3
"""Figure data for the syllables and phonotactics article: the WALS 12A world map and the cluster grids.

Usage:
    python3 -I syllable_figures.py <syllable-map.json> <data-dir> <out_json>

<syllable-map.json> is what syllable_counts.py writes; <data-dir> is the directory fetch.sh fills, of which only
ne/ne_110m_land.geojson (Natural Earth 1:110m land, public domain) is read here. The map uses the projection, size
and land outline of the sound inventories study (inventory_figures.py), so the two articles' maps match. Standard
library only. A rerun on the same inputs writes the same file byte for byte.
"""
import json
import math
import sys
from pathlib import Path

EE_A = (1.340264, -0.081106, 0.000893, 0.003796)
MAP_WIDTH = 1000


def equal_earth(lon: float, lat: float) -> tuple[float, float]:
    a1, a2, a3, a4 = EE_A
    theta = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    x = 2 * math.sqrt(3) * math.radians(lon) * math.cos(theta) / (3 * (9 * a4 * t6 * t2 + 7 * a3 * t6
                                                                      + 3 * a2 * t2 + a1))
    y = theta * (a4 * t6 * t2 + a3 * t6 + a2 * t2 + a1)
    return x, y


EE_X_MAX = equal_earth(180, 0)[0]
EE_Y_MAX = equal_earth(0, 90)[1]
MAP_SCALE = MAP_WIDTH / (2 * EE_X_MAX)
MAP_HEIGHT = round(2 * EE_Y_MAX * MAP_SCALE)


def to_map(lon: float, lat: float) -> tuple[int, int]:
    x, y = equal_earth(lon, lat)
    return round((x + EE_X_MAX) * MAP_SCALE), round((EE_Y_MAX - y) * MAP_SCALE)


def land_path(geojson: dict) -> str:
    parts = []
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                if max(lat for _, lat in ring) < -60:
                    continue  # Antarctica: no languages, and it would take a fifth of the height
                points = []
                for lon, lat in ring:
                    point = to_map(lon, lat)
                    if not points or point != points[-1]:
                        points.append(point)
                if len(points) >= 3:
                    parts.append("M" + " ".join(f"{x} {y}" for x, y in points) + "Z")
    return "".join(parts)


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    counts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    land = json.loads((Path(sys.argv[2]) / "ne" / "ne_110m_land.geojson").read_text(encoding="utf-8"))
    out = Path(sys.argv[3])

    wals = counts["wals12a"]
    if wals["fields"] != ["name", "lat", "lon", "category"]:
        raise ValueError(f"unexpected WALS 12A fields: {wals['fields']}")
    points = sorted([*to_map(lon, lat), category] for _, lat, lon, category in wals["rows"])
    grids = [{key: grid[key] for key in ("lect", "source", "first", "second", "classes", "onsets")}
             for grid in counts["onset_grids"]]
    figures = {
        "source": "WALS Online v2020.6 feature 12A (Maddieson 2013), CC BY 4.0; Phonotacticon 1.0 (Joo & Hsu 2024), "
                  "CC BY 4.0, with the fixes listed in syllable-counts.md 4.8. Derived data.",
        "map": {"width": MAP_WIDTH, "height": MAP_HEIGHT, "land": land_path(land),
                "categories": wals["categories"], "points": points},
        "grids": grids,
    }
    payload = json.dumps(figures, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
    out.write_text(payload, encoding="utf-8")
    print(f"{out}: {len(payload.encode('utf-8'))} bytes, {len(points)} map points, {len(grids)} grids")


if __name__ == "__main__":
    main()
