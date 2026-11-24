#!/usr/bin/env python3
"""Convert Natural Earth 1:110m TopoJSON (npm package `world-atlas`, public domain)
into data/world_map.json for the location-select screen.

Usage:
    npm pack world-atlas@2 && tar xzf world-atlas-*.tgz
    python3 tools/build_world_map.py package/land-110m.json package/countries-110m.json data/world_map.json

Output: {"land": [[lon, lat, lon, lat, ...], ...],   outer land rings
         "holes": [...],                              lakes/seas cut out of land
         "borders": [[lon, lat, ...], ...]}           shared country borders
"""
import json
import sys
from collections import Counter


def decode_arcs(topo):
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    return arcs


def ring_points(ring, arcs):
    pts = []
    for i in ring:
        a = arcs[i] if i >= 0 else list(reversed(arcs[~i]))
        pts.extend(a[1:] if pts else a)
    return pts


def polygons(geom):
    if geom["type"] == "Polygon":
        return [geom["arcs"]]
    if geom["type"] == "MultiPolygon":
        return geom["arcs"]
    if geom["type"] == "GeometryCollection":
        out = []
        for g in geom["geometries"]:
            out.extend(polygons(g))
        return out
    return []


def unwrap(pts):
    """Make longitudes continuous across the antimeridian (may go beyond +-180)."""
    out = [pts[0]]
    for x, y in pts[1:]:
        px = out[-1][0]
        while x - px > 180:
            x -= 360
        while x - px < -180:
            x += 360
        out.append((x, y))
    return out


def clip_lon(pts, lo, hi):
    """Sutherland-Hodgman clip of a closed ring to lo <= lon <= hi."""
    def clip(ring, inside, cross):
        res = []
        for i in range(len(ring)):
            cur, prev = ring[i], ring[i - 1]
            if inside(cur):
                if not inside(prev):
                    res.append(cross(prev, cur))
                res.append(cur)
            elif inside(prev):
                res.append(cross(prev, cur))
        return res

    def at_x(xv):
        def f(a, b):
            t = (xv - a[0]) / (b[0] - a[0])
            return (xv, a[1] + t * (b[1] - a[1]))
        return f

    ring = clip(pts, lambda p: p[0] >= lo, at_x(lo))
    if ring:
        ring = clip(ring, lambda p: p[0] <= hi, at_x(hi))
    return ring


def split_ring(pts):
    """Unwrap a ring and return the pieces that fall inside -180..180."""
    u = unwrap(pts)
    xs = [p[0] for p in u]
    if min(xs) >= -180 and max(xs) <= 180:
        return [pts]
    pieces = []
    for shift in (-360, 0, 360):
        shifted = [(x + shift, y) for x, y in u]
        piece = clip_lon(shifted, -180, 180)
        if len(piece) >= 3:
            pieces.append(piece)
    return pieces


def split_line(pts):
    """Break a polyline wherever it jumps across the antimeridian."""
    lines, cur = [], [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - cur[-1][0]) > 180:
            lines.append(cur)
            cur = []
        cur.append(p)
    lines.append(cur)
    return [l for l in lines if len(l) >= 2]


def flat(pts):
    out = []
    prev = None
    for x, y in pts:
        p = (round(x, 2), round(y, 2))
        if p != prev:
            out.extend(p)
            prev = p
    return out


def main(land_path, countries_path, out_path):
    land = json.load(open(land_path))
    arcs = decode_arcs(land)
    rings, holes = [], []
    for poly in polygons(land["objects"]["land"]):
        for k, ring in enumerate(poly):
            for piece in split_ring(ring_points(ring, arcs)):
                pts = flat(piece)
                if len(pts) >= 6:
                    (rings if k == 0 else holes).append(pts)

    countries = json.load(open(countries_path))
    carcs = decode_arcs(countries)
    usage = Counter()
    for poly in polygons(countries["objects"]["countries"]):
        for ring in poly:
            for i in ring:
                usage[i if i >= 0 else ~i] += 1
    borders = [flat(l) for i, n in usage.items() if n > 1 for l in split_line(carcs[i])]

    with open(out_path, "w") as f:
        json.dump({"land": rings, "holes": holes, "borders": borders}, f, separators=(",", ":"))
    print(f"{len(rings)} land rings, {len(holes)} holes, {len(borders)} border lines -> {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
