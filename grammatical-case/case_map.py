#!/usr/bin/env python3
"""World map data for the article on grammatical case: the languages of WALS 49A at the Atlas's coordinates.

Usage:
    python3 -I case_map.py <data-dir> <out_json>

<data-dir> is the directory fetch.sh fills, of which this script reads:
    wals/{values,languages}.csv     WALS Online CLDF v2020.6
    ne/ne_110m_land.geojson         Natural Earth 1:110m land, public domain
The projection (Equal Earth), the size and the land outline are those of the maps in the articles on sound
inventories and on syllables, so the maps match. Each point is [x, y, value, name], where value is the WALS 49A
value (1 no case, 2 to 5 that many cases, 6 six or seven, 7 eight or nine, 8 ten or more, 9 only adverbial cases).
Standard library only. A rerun on the same inputs writes the same file byte for byte.
"""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

FEATURE = "49A"
EXPECTED_LANGUAGES = 261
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


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = Path(sys.argv[1])
    out = Path(sys.argv[2])

    languages = {row["ID"]: row for row in read_csv(data / "wals" / "languages.csv")}
    values = [row for row in read_csv(data / "wals" / "values.csv") if row["Parameter_ID"] == FEATURE]
    if len(values) != EXPECTED_LANGUAGES:
        raise ValueError(f"WALS {FEATURE}: {len(values)} languages, expected {EXPECTED_LANGUAGES}")

    points = []
    for row in values:
        language = languages[row["Language_ID"]]
        x, y = to_map(float(language["Longitude"]), float(language["Latitude"]))
        points.append([x, y, int(row["Value"]), language["Name"]])
    points.sort()

    land = json.loads((data / "ne" / "ne_110m_land.geojson").read_text(encoding="utf-8"))
    figure = {
        "source": f"WALS Online v2020.6 feature {FEATURE} (Iggesen 2013), CC BY 4.0; Natural Earth 1:110m land, "
                  "public domain. Derived data.",
        "width": MAP_WIDTH,
        "height": MAP_HEIGHT,
        "land": land_path(land),
        "points": points,
    }
    payload = json.dumps(figure, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
    out.write_text(payload, encoding="utf-8")
    per_value = Counter(point[2] for point in points)
    print(f"{out}: {len(payload.encode('utf-8'))} bytes, {len(points)} points, "
          + ", ".join(f"value {value}: {count}" for value, count in sorted(per_value.items())))


if __name__ == "__main__":
    main()
