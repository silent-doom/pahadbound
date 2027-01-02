"""Fetch licensed Copernicus DEM GLO-30 backdrop relief and prepare Dhauladhar landscape data.

Produces:
- research/data/copernicus_glo30_dhauladhar_backdrop.json (raw regional DEM grid extract + landmarks)
- assets/backdrop/dhauladhar_backdrop_mesh_data.json (radial-ring mesh vertices/faces + UVs + bounds)
- assets/backdrop/dhauladhar_backdrop_albedo.png (1024x1024 restrained elevation/slope/haze texture)

Source license:
  Copernicus DEM GLO-30 (Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif),
  Copernicus Data Policy (DLR / Airbus Defence and Space / ESA) via AWS Open Data.
"""

from __future__ import annotations

import io
import json
import math
import urllib.request
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image
import tifffile


REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DATA = REPO_ROOT / "research" / "data" / "copernicus_glo30_dhauladhar_backdrop.json"
OUT_DIR = REPO_ROOT / "assets" / "backdrop"
MESH_DATA_PATH = OUT_DIR / "dhauladhar_backdrop_mesh_data.json"
ALBEDO_PATH = OUT_DIR / "dhauladhar_backdrop_albedo.png"
TERRAIN_DATA_PATH = REPO_ROOT / "assets" / "terrain" / "triund_mesh_data.json"

COG_URL = (
    "https://copernicus-dem-30m.s3.amazonaws.com/"
    "Copernicus_DSM_COG_10_N32_00_E076_00_DEM/"
    "Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif"
)

# Local origin copied verbatim from assets/terrain/triund_ridge_terrain.manifest.json
LAT0 = 32.2622609
LON0 = 76.3531713
Z0_ASL = 2795.52
M_PER_DEG_LAT = 110891.409
M_PER_DEG_LON = 94223.184

# Center of the 200 m x 200 m playable patch in Blender Z-up coordinates
PATCH_CENTER_X = 60.0
PATCH_CENTER_Y = -30.0
INNER_HALF_SIZE_M = 104.0  # strictly outside [-40, +160] x [-130, +70]
OUTER_RADIUS_M = 25000.0   # 25 km radial horizon (50 km x 50 km full vista)

N_ANG = 144
N_RAD = 56


class HTTPRangeFile(io.RawIOBase):
    """Seekable HTTP Range reader so only needed COG overview tiles are downloaded."""

    def __init__(self, url: str) -> None:
        self.url = url
        self.pos = 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD")) as resp:
            self.size = int(resp.headers["Content-Length"])
        self.head = self._fetch(0, 131072)

    def _fetch(self, start: int, end_excl: int) -> bytes:
        end_incl = min(end_excl, self.size) - 1
        req = urllib.request.Request(
            self.url, headers={"Range": f"bytes={start}-{end_incl}"}
        )
        with urllib.request.urlopen(req) as resp:
            return resp.read()

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if n < 0:
            n = self.size - self.pos
        if self.pos >= self.size or n == 0:
            return b""
        end = min(self.size, self.pos + n)
        if end <= len(self.head):
            data = self.head[self.pos:end]
        else:
            data = self._fetch(self.pos, end)
        self.pos += len(data)
        return data


def decode_pred3_tile(raw_bytes: bytes, tw: int, th: int) -> np.ndarray:
    """Decode DEFLATE + TIFF Predictor=3 (floating point byte-plane shuffle)."""
    arr_u8 = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(th, 4 * tw)
    undiff = np.cumsum(arr_u8, axis=1, dtype=np.uint8)
    planes = undiff.reshape(th, 4, tw).transpose(0, 2, 1)
    return np.frombuffer(planes.astype(np.uint8).tobytes(), dtype=">f4").reshape(th, tw).astype(np.float32)


def fetch_copernicus_extract() -> Dict[str, object]:
    """Fetch Page 2 (900x900) and Page 1 Tile 2 (south-west ~60 m quadrant) via HTTP Range."""
    f = HTTPRangeFile(COG_URL)
    with tifffile.TiffFile(f) as tif:
        # Page 2: full 1x1 deg tile at 4 arc-sec (~123 m N-S, ~105 m E-W)
        p2 = tif.pages[2]
        f.seek(p2.dataoffsets[0])
        p2_raw = zlib.decompress(f.read(p2.databytecounts[0]))
        arr_p2 = decode_pred3_tile(p2_raw, p2.tilewidth, p2.tilelength)[: p2.imagelength, : p2.imagewidth]

        # Page 1: 1800x1800 at 2 arc-sec (~61.6 m N-S, ~52.3 m E-W); extract tile 2 (r>=1024, c<1024)
        p1 = tif.pages[1]
        tw1, th1 = p1.tilewidth, p1.tilelength
        f.seek(p1.dataoffsets[2])
        p1_t2_raw = zlib.decompress(f.read(p1.databytecounts[2]))
        tile2 = decode_pred3_tile(p1_t2_raw, tw1, th1)

    # Extract +/- 26 km subgrid from Page 2 (4 arc-sec step = 1/900 deg)
    half_deg_lat = 26500.0 / M_PER_DEG_LAT
    half_deg_lon = 26500.0 / M_PER_DEG_LON
    r0 = max(0, int(math.floor((33.0 - (LAT0 + half_deg_lat)) * 900.0)))
    r1 = min(900, int(math.ceil((33.0 - (LAT0 - half_deg_lat)) * 900.0)))
    c0 = max(0, int(math.floor((LON0 - half_deg_lon - 76.0) * 900.0)))
    c1 = min(900, int(math.ceil((LON0 + half_deg_lon - 76.0) * 900.0)))
    sub_p2 = arr_p2[r0:r1, c0:c1]

    # Also store near-field +/- 7 km extract from Page 1 tile 2 (r >= 1024, c < 1024)
    p1_lat_max = LAT0 + 7000.0 / M_PER_DEG_LAT
    p1_lat_min = LAT0 - 7000.0 / M_PER_DEG_LAT
    p1_lon_min = LON0 - 7000.0 / M_PER_DEG_LON
    p1_lon_max = LON0 + 7000.0 / M_PER_DEG_LON
    pr0 = max(1024, int(math.floor((33.0 - p1_lat_max) * 1800.0)))
    pr1 = min(1800, int(math.ceil((33.0 - p1_lat_min) * 1800.0)))
    pc0 = max(0, int(math.floor((p1_lon_min - 76.0) * 1800.0)))
    pc1 = min(1024, int(math.ceil((p1_lon_max - 76.0) * 1800.0)))
    sub_p1 = tile2[pr0 - 1024 : pr1 - 1024, pc0:pc1]

    payload = {
        "source_tile": "Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif",
        "source_url": COG_URL,
        "license": "Copernicus Data Policy (DLR / Airbus Defence and Space / ESA)",
        "horizontal_crs": "EPSG:4326 (WGS84-G1150)",
        "vertical_datum": "EGM2008",
        "origin_reference": {"lat": LAT0, "lon": LON0, "elevation_asl_m": Z0_ASL},
        "overview_p2": {
            "pixel_scale_deg": 1.0 / 900.0,
            "top_left_lat": 33.0 - r0 / 900.0,
            "top_left_lon": 76.0 + c0 / 900.0,
            "shape": list(sub_p2.shape),
            "elevations_m": np.round(sub_p2, 2).tolist(),
        },
        "nearfield_p1": {
            "pixel_scale_deg": 1.0 / 1800.0,
            "top_left_lat": 33.0 - pr0 / 1800.0,
            "top_left_lon": 76.0 + pc0 / 1800.0,
            "shape": list(sub_p1.shape),
            "elevations_m": np.round(sub_p1, 2).tolist(),
        },
    }
    RESEARCH_DATA.parent.mkdir(parents=True, exist_ok=True)
    RESEARCH_DATA.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def bilinear_sample_grid(
    elev: np.ndarray,
    top_lat: float,
    left_lon: float,
    step_deg: float,
    x_m: np.ndarray,
    y_m: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    """Bilinearly sample elevation (m ASL) and valid mask at local (x_m, y_m) coords."""
    lats = LAT0 + y_m / M_PER_DEG_LAT
    lons = LON0 + x_m / M_PER_DEG_LON
    rf = (top_lat - lats) / step_deg
    cf = (lons - left_lon) / step_deg

    h, w = elev.shape
    valid = (rf >= 0.0) & (rf <= h - 1.0001) & (cf >= 0.0) & (cf <= w - 1.0001)

    r_clamped = np.clip(rf, 0.0, h - 1.0001)
    c_clamped = np.clip(cf, 0.0, w - 1.0001)
    r0 = np.floor(r_clamped).astype(np.int32)
    c0 = np.floor(c_clamped).astype(np.int32)
    r1 = np.minimum(r0 + 1, h - 1)
    c1 = np.minimum(c0 + 1, w - 1)
    dr = r_clamped - r0
    dc = c_clamped - c0

    z = (
        elev[r0, c0] * (1.0 - dr) * (1.0 - dc)
        + elev[r1, c0] * dr * (1.0 - dc)
        + elev[r0, c1] * (1.0 - dr) * dc
        + elev[r1, c1] * dr * dc
    )
    return z, valid


def sample_combined_elevation_local(dem: Dict[str, object], x_m: np.ndarray, y_m: np.ndarray) -> np.ndarray:
    """Sample combined P1 (nearfield) + P2 (regional) elevation relative to Z0_ASL (metres)."""
    p2 = dem["overview_p2"]
    p1 = dem["nearfield_p1"]
    e2 = np.asarray(p2["elevations_m"], dtype=np.float32)
    e1 = np.asarray(p1["elevations_m"], dtype=np.float32)

    z2, _ = bilinear_sample_grid(e2, float(p2["top_left_lat"]), float(p2["top_left_lon"]), float(p2["pixel_scale_deg"]), x_m, y_m)
    z1, v1 = bilinear_sample_grid(e1, float(p1["top_left_lat"]), float(p1["top_left_lon"]), float(p1["pixel_scale_deg"]), x_m, y_m)

    # Blend smoothly across the Page 1 boundary (4.5 km -> 6.5 km)
    dist = np.hypot(x_m - PATCH_CENTER_X, y_m - PATCH_CENTER_Y)
    w1 = np.where(v1, np.clip((6400.0 - dist) / 1800.0, 0.0, 1.0), 0.0)
    z_asl = w1 * z1 + (1.0 - w1) * z2
    return z_asl - Z0_ASL


def build_albedo_texture(dem: Dict[str, object], tex_size: int = 1024) -> None:
    """Generate a restrained alpine biome + snowline + atmospheric haze albedo map."""
    span_m = OUTER_RADIUS_M * 2.0 + 1000.0  # covers [-25500, +25500] around PATCH_CENTER
    x_min = PATCH_CENTER_X - span_m * 0.5
    x_max = PATCH_CENTER_X + span_m * 0.5
    y_min = PATCH_CENTER_Y - span_m * 0.5
    y_max = PATCH_CENTER_Y + span_m * 0.5

    # v=1 (top row in image) corresponds to +North (+Y_max)
    xs = np.linspace(x_min, x_max, tex_size, dtype=np.float32)
    ys = np.linspace(y_max, y_min, tex_size, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)

    z_local = sample_combined_elevation_local(dem, gx, gy)
    z_asl = z_local + Z0_ASL
    cell_m = span_m / (tex_size - 1)
    dz_dy, dz_dx = np.gradient(z_local, cell_m)
    slope = np.hypot(dz_dx, dz_dy)
    dist = np.hypot(gx - PATCH_CENTER_X, gy - PATCH_CENTER_Y)

    # Subtle deterministic variation (hashless multi-freq trig ridges/strata)
    tex_var = (
        0.5 * np.sin(gx * 0.0022 + gy * 0.0017)
        + 0.3 * np.cos(gx * 0.0061 - gy * 0.0053)
        + 0.2 * np.sin((gx + gy) * 0.013)
    )

    # Elevation-band base colors in linear RGB (restrained, matte Himalayan tones)
    # Kangra Valley / lower foothills (<1700 m): muted warm green-olive & hazy grey-brown
    c_valley = np.array([0.115, 0.140, 0.088], dtype=np.float32)
    # Moist temperate oak-rhododendron / pine belt (1700 - 2850 m)
    c_forest = np.array([0.072, 0.112, 0.056], dtype=np.float32)
    # Subalpine meadow / ridge turf matching Triund patch (~2700 - 3250 m)
    c_meadow = np.array([0.135, 0.160, 0.082], dtype=np.float32)
    # Dhauladhar slate / granitoid cliff rock (3150 - 5200 m)
    c_rock_dark = np.array([0.128, 0.132, 0.140], dtype=np.float32)
    c_rock_light = np.array([0.215, 0.212, 0.205], dtype=np.float32)
    # Wind-scoured alpine snow/firn above ~3850 m on slopes < 45 deg
    c_snow = np.array([0.620, 0.655, 0.700], dtype=np.float32)
    # Godot sky color (0.57, 0.72, 0.88) sRGB -> approx linear for coherent aerial haze
    sky_srgb = np.array([0.57, 0.72, 0.88], dtype=np.float32)
    sky_lin = np.power(sky_srgb, 2.2)

    # Smooth elevation transitions
    w_forest = np.clip((z_asl - 1400.0) / 550.0, 0.0, 1.0)
    w_meadow = np.clip((z_asl - 2550.0) / 420.0, 0.0, 1.0) * np.clip((3450.0 - z_asl) / 450.0, 0.0, 1.0)
    w_alpine = np.clip((z_asl - 3050.0) / 450.0, 0.0, 1.0)

    rgb = c_valley * (1.0 - w_forest[..., None]) + c_forest * w_forest[..., None]
    rgb = rgb * (1.0 - 0.75 * w_meadow[..., None]) + c_meadow * (0.75 * w_meadow[..., None])

    # Blend rock on steep slopes even lower down, and dominantly above 3100 m
    w_steep = np.clip((slope - 0.42) / 0.40, 0.0, 1.0)
    w_rock = np.maximum(w_alpine, w_steep * 0.85)
    rock_mix = np.clip(0.45 + 0.30 * tex_var - 0.25 * w_steep, 0.0, 1.0)
    rock_col = c_rock_dark * (1.0 - rock_mix[..., None]) + c_rock_light * rock_mix[..., None]
    rgb = rgb * (1.0 - w_rock[..., None]) + rock_col * w_rock[..., None]

    # Snowline on gentler alpine slopes/ridges (>3850 m ASL, north-facing bias)
    north_bias = np.clip(dz_dy * -0.35, -0.15, 0.20)  # +dz/dy facing South -> negative faces North
    snow_thresh = 3920.0 - 220.0 * north_bias + 90.0 * tex_var
    w_snow_elev = np.clip((z_asl - snow_thresh) / 340.0, 0.0, 1.0)
    w_snow_slope = np.clip((0.92 - slope) / 0.35, 0.0, 1.0)  # sheds snow above ~42 deg
    w_snow = w_snow_elev * w_snow_slope
    rgb = rgb * (1.0 - w_snow[..., None]) + c_snow * w_snow[..., None]

    # Subtle micro-relief contrast modulation
    rgb = np.clip(rgb * (1.0 + 0.08 * tex_var[..., None]), 0.015, 0.85)

    # Aerial perspective haze toward sky starting gradually from 3 km -> 25 km
    haze = 0.56 * np.clip((dist - 2800.0) / 22200.0, 0.0, 1.0) ** 1.15
    # Valley basins slightly hazier below 1600 m ASL
    valley_haze = 0.28 * np.clip((1800.0 - z_asl) / 1100.0, 0.0, 1.0) * np.clip((dist - 1200.0) / 4000.0, 0.0, 1.0)
    total_haze = np.clip(haze + valley_haze * (1.0 - haze), 0.0, 0.68)
    rgb = rgb * (1.0 - total_haze[..., None]) + sky_lin * total_haze[..., None]

    srgb = np.clip(np.power(rgb, 1.0 / 2.2) * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(srgb, mode="RGB").save(ALBEDO_PATH, optimize=True)


def sample_terrain_grid_border(terrain_grid: Dict[str, object], x_m: np.ndarray, y_m: np.ndarray) -> np.ndarray:
    """Bilinearly sample playable triund_mesh_data elevation clamped to [-40,160]x[-130,70]."""
    xmin, ymin = float(terrain_grid["x_min"]), float(terrain_grid["y_min"])
    sp = float(terrain_grid["spacing_m"])
    nx, ny = int(terrain_grid["nx"]), int(terrain_grid["ny"])
    zg = np.asarray(terrain_grid["z"], dtype=np.float32)

    fx = np.clip((x_m - xmin) / sp, 0.0, nx - 1.0001)
    fy = np.clip((y_m - ymin) / sp, 0.0, ny - 1.0001)
    ix = np.floor(fx).astype(np.int32)
    iy = np.floor(fy).astype(np.int32)
    dx = fx - ix
    dy = fy - iy
    return (
        zg[iy, ix] * (1.0 - dy) * (1.0 - dx)
        + zg[iy, ix + 1] * (1.0 - dy) * dx
        + zg[iy + 1, ix] * dy * (1.0 - dx)
        + zg[iy + 1, ix + 1] * dy * dx
    )


def build_radial_mesh_data(dem: Dict[str, object], variant: str = "v1") -> Dict[str, object]:
    """Build concentric rectangular-to-circular ring grid (v2 fixes winding and overlaps seam)."""
    span_m = OUTER_RADIUS_M * 2.0 + 1000.0
    x_min = PATCH_CENTER_X - span_m * 0.5
    y_min = PATCH_CENTER_Y - span_m * 0.5

    if variant == "v2":
        inner_r = 95.0  # overlaps 5 m inside [-40, 160] x [-130, 70]
        # Pin ring 0 at 95 m, ring 1 at 100 m (exact playable edge), then expand to 25 km
        t_tail = np.linspace(0.0, 1.0, N_RAD - 1)
        radii_tail = 100.0 + (OUTER_RADIUS_M - 100.0) * (t_tail ** 2.15)
        radii = np.concatenate([[inner_r], radii_tail])
    else:
        inner_r = INNER_HALF_SIZE_M
        t_vals = np.linspace(0.0, 1.0, N_RAD)
        radii = inner_r + (OUTER_RADIUS_M - inner_r) * (t_vals ** 2.15)

    thetas = np.linspace(0.0, math.tau, N_ANG, endpoint=False)

    verts: List[List[float]] = []
    uvs: List[List[float]] = []

    xs_grid = np.zeros((N_RAD, N_ANG), dtype=np.float32)
    ys_grid = np.zeros((N_RAD, N_ANG), dtype=np.float32)

    for r_idx, r in enumerate(radii):
        # Smooth morph from exact square boundary (near patch) to circular ring (by ~900 m)
        square_blend = max(0.0, min(1.0, 1.0 - max(0.0, r - 100.0) / 900.0))
        for a_idx, th in enumerate(thetas):
            ct, st = math.cos(th), math.sin(th)
            cheb = max(abs(ct), abs(st), 1e-6)
            rx_sq = r * ct / cheb
            ry_sq = r * st / cheb
            rx_ci = r * ct
            ry_ci = r * st
            x = PATCH_CENTER_X + square_blend * rx_sq + (1.0 - square_blend) * rx_ci
            y = PATCH_CENTER_Y + square_blend * ry_sq + (1.0 - square_blend) * ry_ci
            xs_grid[r_idx, a_idx] = x
            ys_grid[r_idx, a_idx] = y

    z_dem = sample_combined_elevation_local(dem, xs_grid, ys_grid)

    if variant == "v2":
        terrain_data = json.loads(TERRAIN_DATA_PATH.read_text(encoding="utf-8"))
        z_edge = sample_terrain_grid_border(terrain_data["grid"], xs_grid, ys_grid)
        z_grid = z_dem.copy()
        for r_idx, r in enumerate(radii):
            if r <= 96.0:
                # 5 m inside patch boundary: sit 2.2 m beneath playable terrain (zero poke-through)
                z_grid[r_idx, :] = z_edge[r_idx, :] - 2.2
            elif r <= 100.5:
                # Exact patch edge: tuck 0.35 m strictly beneath edge (zero gap, zero poke-through)
                z_grid[r_idx, :] = z_edge[r_idx, :] - 0.35
            elif r < 440.0:
                u_s = (r - 100.0) / 340.0
                s_w = u_s * u_s * (3.0 - 2.0 * u_s)
                z_grid[r_idx, :] = (1.0 - s_w) * (z_edge[r_idx, :] - 0.35) + s_w * z_dem[r_idx, :]
    else:
        z_grid = z_dem
        for r_idx, r in enumerate(radii):
            skirt_dip = -3.8 * max(0.0, 1.0 - (r - INNER_HALF_SIZE_M) / 160.0)
            z_grid[r_idx, :] += skirt_dip

    for r_idx in range(N_RAD):
        for a_idx in range(N_ANG):
            x = float(xs_grid[r_idx, a_idx])
            y = float(ys_grid[r_idx, a_idx])
            z = float(z_grid[r_idx, a_idx])
            verts.append([round(x, 3), round(y, 3), round(z, 3)])
            u = (x - x_min) / span_m
            v = (y - y_min) / span_m
            uvs.append([round(u, 6), round(v, 6)])

    faces: List[List[int]] = []
    for r_idx in range(N_RAD - 1):
        for a_idx in range(N_ANG):
            a_next = (a_idx + 1) % N_ANG
            v00 = r_idx * N_ANG + a_idx
            v01 = r_idx * N_ANG + a_next
            v11 = (r_idx + 1) * N_ANG + a_next
            v10 = (r_idx + 1) * N_ANG + a_idx
            # v2 fixes inverted winding so (v10-v00) x (v01-v00) points +Z_up (visible top face)
            if variant == "v2":
                faces.append([v00, v10, v11, v01])
            else:
                faces.append([v00, v01, v11, v10])

    z_vals = np.array([v[2] for v in verts])
    x_vals = np.array([v[0] for v in verts])
    y_vals = np.array([v[1] for v in verts])

    out_json = OUT_DIR / ("dhauladhar_backdrop_mesh_data_v2.json" if variant == "v2" else "dhauladhar_backdrop_mesh_data.json")
    payload = {
        "variant": variant,
        "n_rad": N_RAD,
        "n_ang": N_ANG,
        "vertex_count": len(verts),
        "quad_count": len(faces),
        "triangle_count": len(faces) * 2,
        "patch_center_m": [PATCH_CENTER_X, PATCH_CENTER_Y],
        "inner_half_size_m": inner_r,
        "outer_radius_m": OUTER_RADIUS_M,
        "winding": "CCW_up (+Z_blender / +Y_gltf)" if variant == "v2" else "inverted_down (-Z_blender)",
        "bounds_blender_z_up_m": {
            "min": [round(float(x_vals.min()), 2), round(float(y_vals.min()), 2), round(float(z_vals.min()), 2)],
            "max": [round(float(x_vals.max()), 2), round(float(y_vals.max()), 2), round(float(z_vals.max()), 2)],
        },
        "vertices": verts,
        "uvs": uvs,
        "faces": faces,
    }
    out_json.write_text(json.dumps(payload), encoding="utf-8")
    return payload


BACKDROP_DIR_DEFAULT = OUT_DIR
ALBEDO_V3_PATH = OUT_DIR / "dhauladhar_backdrop_albedo_v3.png"
MESH_DATA_V3_PATH = OUT_DIR / "dhauladhar_backdrop_mesh_data_v3.json"
ALBEDO_V4_PATH = OUT_DIR / "dhauladhar_backdrop_albedo_v4.png"
NORMAL_V4_PATH = OUT_DIR / "dhauladhar_backdrop_normal_v4.png"
MESH_DATA_V4_PATH = OUT_DIR / "dhauladhar_backdrop_mesh_data_v4.json"
RADIAL_UV_EXP = 0.55


def _value_noise_2d(h: int, w: int, grid_res: int, seed: int) -> np.ndarray:
    """Fast bilinearly interpolated value noise on [0, 1]."""
    rng = np.random.default_rng(seed)
    g = rng.random((grid_res, grid_res), dtype=np.float32)
    ys = np.linspace(0.0, grid_res - 1.001, h, dtype=np.float32)
    xs = np.linspace(0.0, grid_res - 1.001, w, dtype=np.float32)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    yi1 = np.minimum(yi + 1, grid_res - 1)
    xi1 = np.minimum(xi + 1, grid_res - 1)
    dy = (ys - yi)[:, None]
    dx = (xs - xi)[None, :]
    dy = dy * dy * (3.0 - 2.0 * dy)
    dx = dx * dx * (3.0 - 2.0 * dx)
    return (
        (1.0 - dy) * ((1.0 - dx) * g[yi[:, None], xi[None, :]] + dx * g[yi[:, None], xi1[None, :]])
        + dy * ((1.0 - dx) * g[yi1[:, None], xi[None, :]] + dx * g[yi1[:, None], xi1[None, :]])
    ).astype(np.float32)


def _separable_gauss(arr: np.ndarray, sigma_px: float) -> np.ndarray:
    """Fast separable 1D-convolved Gaussian blur for DEM couloir curvature."""
    r = max(2, int(math.ceil(2.5 * sigma_px)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1, dtype=np.float32) / sigma_px) ** 2)
    k /= np.sum(k)
    pad_x = np.pad(arr, ((0, 0), (r, r)), mode="edge")
    tmp = np.zeros_like(arr, dtype=np.float32)
    for idx, w in enumerate(k):
        tmp += w * pad_x[:, idx : idx + arr.shape[1]]
    pad_y = np.pad(tmp, ((r, r), (0, 0)), mode="edge")
    out = np.zeros_like(arr, dtype=np.float32)
    for idx, w in enumerate(k):
        out += w * pad_y[idx : idx + arr.shape[0], :]
    return out


def build_v3_radial_uv_mesh_and_albedo(dem: Dict[str, object], tex_size: int = 2048) -> Dict[str, object]:
    """Preserve exact v2 vertices/faces while warping UVs radially (r^0.55) for sharp 0.2-5 km flanks."""
    v2_mesh_path = OUT_DIR / "dhauladhar_backdrop_mesh_data_v2.json"
    v2_data = json.loads(v2_mesh_path.read_text(encoding="utf-8"))
    verts = v2_data["vertices"]
    span_r = OUTER_RADIUS_M + 500.0

    # Warp UVs radially around PATCH_CENTER so 0.2-3 km slopes receive ~6.5x higher texel density
    new_uvs: List[List[float]] = []
    for x, y, _ in verts:
        dx = x - PATCH_CENTER_X
        dy = y - PATCH_CENTER_Y
        r = math.hypot(dx, dy)
        if r < 1e-6:
            new_uvs.append([0.5, 0.5])
        else:
            s = min(1.0, (r / span_r) ** RADIAL_UV_EXP) * 0.495
            u = 0.5 + s * (dx / r)
            v = 0.5 + s * (dy / r)
            new_uvs.append([round(u, 6), round(v, 6)])

    v3_data = dict(v2_data)
    v3_data["variant"] = "v3"
    v3_data["radial_uv_exponent"] = RADIAL_UV_EXP
    v3_data["uvs"] = new_uvs
    MESH_DATA_V3_PATH.write_text(json.dumps(v3_data), encoding="utf-8")

    # Map each (u, v) pixel in tex_size x tex_size back to exact world (gx, gy) via inverse r = span_r * (s/0.495)^(1/exp)
    us = np.linspace(0.0, 1.0, tex_size, dtype=np.float32)
    vs = np.linspace(1.0, 0.0, tex_size, dtype=np.float32)
    ug, vg = np.meshgrid(us, vs)
    du = ug - 0.5
    dv = vg - 0.5
    s_rad = np.hypot(du, dv)
    s_norm = np.clip(s_rad / 0.495, 0.0, 1.05)
    r_world = span_r * np.power(s_norm, 1.0 / RADIAL_UV_EXP)
    inv_s = np.where(s_rad > 1e-6, 1.0 / np.maximum(s_rad, 1e-6), 0.0)
    gx = PATCH_CENTER_X + r_world * du * inv_s
    gy = PATCH_CENTER_Y + r_world * dv * inv_s

    z_local = sample_combined_elevation_local(dem, gx, gy)
    z_asl = z_local + Z0_ASL
    # Compute DEM slope & concavity cleanly in world space (central differences at +/- 60 m step)
    eps = 60.0
    zx_p = sample_combined_elevation_local(dem, gx + eps, gy)
    zx_m = sample_combined_elevation_local(dem, gx - eps, gy)
    zy_p = sample_combined_elevation_local(dem, gx, gy + eps)
    zy_m = sample_combined_elevation_local(dem, gx, gy - eps)
    dz_dx = (zx_p - zx_m) / (2.0 * eps)
    dz_dy = (zy_p - zy_m) / (2.0 * eps)
    slope = np.hypot(dz_dx, dz_dy)
    # Multi-scale DEM couloir concavity (~240 m aperture) directly in world metres
    eps_c = 220.0
    z_avg = 0.25 * (
        sample_combined_elevation_local(dem, gx + eps_c, gy)
        + sample_combined_elevation_local(dem, gx - eps_c, gy)
        + sample_combined_elevation_local(dem, gx, gy + eps_c)
        + sample_combined_elevation_local(dem, gx, gy - eps_c)
    )
    concavity = np.clip((z_avg - z_local) / 42.0, -1.0, 1.0)
    dist = r_world

    # World-space continuous procedural detail (so near 0.3 km flanks and 12 km peaks share crisp physical grain)
    # Use multi-freq UV noise + world-space rotated ridges
    n_broad = _value_noise_2d(tex_size, tex_size, 48, seed=401)
    n_chute = _value_noise_2d(tex_size, tex_size, 180, seed=409)
    n_ledge = _value_noise_2d(tex_size, tex_size, 460, seed=419)
    n_canopy = _value_noise_2d(tex_size, tex_size, 1024, seed=431)
    fbm_rock = 0.34 * n_broad + 0.32 * n_chute + 0.24 * n_ledge + 0.10 * n_canopy

    ang = math.radians(122.0)
    wx_n = (gx - PATCH_CENTER_X) / 1400.0
    wy_n = (gy - PATCH_CENTER_Y) / 1400.0
    u_r = wx_n * math.cos(ang) + wy_n * math.sin(ang)
    v_r = -wx_n * math.sin(ang) + wy_n * math.cos(ang)
    striation = 0.5 + 0.5 * np.sin((u_r * 6.5 + v_r * 1.4 + n_chute * 3.8) * math.tau * 0.4)

    # Calibrated restrained Dhauladhar tones (Cloud_toching_THe_Mountains.jpg / 8679784957.jpg) in linear RGB
    c_valley = np.array([0.088, 0.106, 0.068], dtype=np.float32)
    c_forest_dark = np.array([0.032, 0.050, 0.025], dtype=np.float32)
    c_forest_crown = np.array([0.072, 0.092, 0.042], dtype=np.float32)
    c_meadow_olive = np.array([0.102, 0.116, 0.064], dtype=np.float32)
    c_meadow_straw = np.array([0.162, 0.150, 0.088], dtype=np.float32)
    c_rock_shadow = np.array([0.072, 0.076, 0.084], dtype=np.float32)
    c_rock_mid = np.array([0.148, 0.150, 0.154], dtype=np.float32)
    c_scree_pale = np.array([0.242, 0.234, 0.218], dtype=np.float32)
    c_snow = np.array([0.660, 0.690, 0.735], dtype=np.float32)
    sky_lin = np.power(np.array([0.57, 0.72, 0.88], dtype=np.float32), 2.2)

    w_forest = np.clip((z_asl - 1350.0) / 550.0, 0.0, 1.0)
    w_meadow = np.clip((z_asl - 2550.0) / 380.0, 0.0, 1.0) * np.clip((3380.0 - z_asl) / 420.0, 0.0, 1.0)
    w_alpine = np.clip((z_asl - 3020.0) / 420.0, 0.0, 1.0)

    canopy_mix = np.clip((0.52 * n_canopy + 0.33 * n_ledge + 0.15 * n_broad - 0.14) * 1.45, 0.0, 1.0)
    forest_col = c_forest_dark * (1.0 - canopy_mix[..., None]) + c_forest_crown * canopy_mix[..., None]
    meadow_mix = np.clip((0.52 * n_chute + 0.48 * n_ledge - 0.14) * 1.4, 0.0, 1.0)
    meadow_col = c_meadow_olive * (1.0 - meadow_mix[..., None]) + c_meadow_straw * meadow_mix[..., None]

    meadow_veg_w = w_meadow * np.clip((0.70 - 0.38 * n_broad - 0.25 * slope), 0.0, 1.0)
    rgb = c_valley * (1.0 - w_forest[..., None]) + forest_col * w_forest[..., None]
    rgb = rgb * (1.0 - 0.65 * meadow_veg_w[..., None]) + meadow_col * (0.65 * meadow_veg_w[..., None])

    w_steep = np.clip((slope - 0.34) / 0.36, 0.0, 1.0)
    chute_exposure = np.clip(w_steep * (0.42 + 0.58 * fbm_rock) + 0.38 * np.maximum(0.0, concavity) * w_steep, 0.0, 1.0)
    w_rock = np.maximum(w_alpine * np.clip(0.55 + 0.55 * fbm_rock, 0.0, 1.0), chute_exposure * 0.92)

    scree_w = np.clip((0.50 * striation + 0.50 * n_ledge + 0.35 * concavity - 0.34) * 1.6, 0.0, 1.0)
    shadow_w = np.clip((0.45 * (1.0 - fbm_rock) + 0.40 * np.maximum(0.0, -concavity) + 0.20 * w_steep - 0.24) * 1.35, 0.0, 1.0)
    rock_col = c_rock_mid * (1.0 - 0.68 * shadow_w[..., None]) + c_rock_shadow * (0.68 * shadow_w[..., None])
    rock_col = rock_col * (1.0 - 0.58 * scree_w[..., None]) + c_scree_pale * (0.58 * scree_w[..., None])
    rgb = rgb * (1.0 - w_rock[..., None]) + rock_col * w_rock[..., None]

    # Couloir-channeled snow ribbons
    north_bias = np.clip(dz_dy * -0.35, -0.15, 0.22)
    couloir_boost = 300.0 * np.maximum(0.0, concavity) - 180.0 * np.maximum(0.0, -concavity)
    snow_thresh = 3980.0 - 220.0 * north_bias - couloir_boost + 140.0 * (0.5 - fbm_rock)
    w_snow_elev = np.clip((z_asl - snow_thresh) / 150.0, 0.0, 1.0)
    w_snow_slope = np.clip((1.05 - slope) / 0.32, 0.0, 1.0)
    w_snow_detail = np.clip(0.42 + 0.65 * (0.55 * n_ledge + 0.45 * striation) + 0.42 * concavity, 0.0, 1.0)
    w_snow = np.clip(w_snow_elev * w_snow_slope * w_snow_detail * 1.25, 0.0, 1.0)
    rgb = rgb * (1.0 - w_snow[..., None]) + c_snow * w_snow[..., None]

    # Crisp micro-contrast modulation
    rgb = np.clip(rgb * (0.86 + 0.28 * (0.5 * n_ledge + 0.5 * n_canopy)[..., None]), 0.012, 0.88)

    haze = 0.50 * np.clip((dist - 4200.0) / 20800.0, 0.0, 1.0) ** 1.18
    valley_haze = 0.30 * np.clip((1650.0 - z_asl) / 1000.0, 0.0, 1.0) * np.clip((dist - 1600.0) / 4200.0, 0.0, 1.0)
    total_haze = np.clip(haze + valley_haze * (1.0 - haze), 0.0, 0.66)
    rgb = rgb * (1.0 - total_haze[..., None]) + sky_lin * total_haze[..., None]

    srgb = np.clip(np.power(rgb, 1.0 / 2.2) * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(srgb, mode="RGB").save(ALBEDO_V3_PATH, optimize=True)
    return v3_data


def _world_periodic_noise(gx: np.ndarray, gy: np.ndarray, wavelength_m: float, seed: int, res: int = 128) -> np.ndarray:
    """Isotropic periodic 2D value noise evaluated directly in world metres (zero radial UV blur)."""
    rng = np.random.default_rng(seed)
    g = rng.random((res, res), dtype=np.float32)
    fu = np.mod(gx / wavelength_m, 1.0) * res
    fv = np.mod(gy / wavelength_m, 1.0) * res
    x0 = np.floor(fu).astype(np.int32) % res
    y0 = np.floor(fv).astype(np.int32) % res
    x1 = (x0 + 1) % res
    y1 = (y0 + 1) % res
    dx = fu - np.floor(fu)
    dy = fv - np.floor(fv)
    dx = dx * dx * (3.0 - 2.0 * dx)
    dy = dy * dy * (3.0 - 2.0 * dy)
    return (
        (1.0 - dy) * ((1.0 - dx) * g[y0, x0] + dx * g[y0, x1])
        + dy * ((1.0 - dx) * g[y1, x0] + dx * g[y1, x1])
    ).astype(np.float32)


def build_v4_crisp_backdrop_data(dem: Dict[str, object], tex_size: int = 2048, normal_size: int = 1024) -> Dict[str, object]:
    """Preserve exact v3 radial-UV mesh while upgrading world-metric forest, crisp rock/snow transitions, and 1024px normal."""
    v3_mesh_path = OUT_DIR / "dhauladhar_backdrop_mesh_data_v3.json"
    v3_data = json.loads(v3_mesh_path.read_text(encoding="utf-8"))
    v4_data = dict(v3_data)
    v4_data["variant"] = "v4"
    MESH_DATA_V4_PATH.write_text(json.dumps(v4_data), encoding="utf-8")

    span_r = OUTER_RADIUS_M + 500.0
    us = np.linspace(0.0, 1.0, tex_size, dtype=np.float32)
    vs = np.linspace(1.0, 0.0, tex_size, dtype=np.float32)
    ug, vg = np.meshgrid(us, vs)
    du = ug - 0.5
    dv = vg - 0.5
    s_rad = np.hypot(du, dv)
    s_norm = np.clip(s_rad / 0.495, 0.0, 1.05)
    r_world = span_r * np.power(s_norm, 1.0 / RADIAL_UV_EXP)
    inv_s = np.where(s_rad > 1e-6, 1.0 / np.maximum(s_rad, 1e-6), 0.0)
    gx = PATCH_CENTER_X + r_world * du * inv_s
    gy = PATCH_CENTER_Y + r_world * dv * inv_s

    z_local = sample_combined_elevation_local(dem, gx, gy)
    z_asl = z_local + Z0_ASL
    eps = 60.0
    zx_p = sample_combined_elevation_local(dem, gx + eps, gy)
    zx_m = sample_combined_elevation_local(dem, gx - eps, gy)
    zy_p = sample_combined_elevation_local(dem, gx, gy + eps)
    zy_m = sample_combined_elevation_local(dem, gx, gy - eps)
    dz_dx = (zx_p - zx_m) / (2.0 * eps)
    dz_dy = (zy_p - zy_m) / (2.0 * eps)
    slope = np.hypot(dz_dx, dz_dy)

    eps_c = 220.0
    z_avg = 0.25 * (
        sample_combined_elevation_local(dem, gx + eps_c, gy)
        + sample_combined_elevation_local(dem, gx - eps_c, gy)
        + sample_combined_elevation_local(dem, gx, gy + eps_c)
        + sample_combined_elevation_local(dem, gx, gy - eps_c)
    )
    concavity = np.clip((z_avg - z_local) / 38.0, -1.0, 1.0)
    dist = r_world

    # Isotropic world-metric noise bands (sharp at 150 m near trail AND out to 25 km peaks)
    n_ridge = _world_periodic_noise(gx, gy, 1800.0, seed=503)
    n_spur = _world_periodic_noise(gx, gy, 620.0, seed=509)
    n_crag = _world_periodic_noise(gx, gy, 210.0, seed=521)
    n_fine = _world_periodic_noise(gx, gy, 72.0, seed=541)
    n_tree = _world_periodic_noise(gx, gy, 26.0, seed=557)
    fbm_rock = 0.30 * n_ridge + 0.30 * n_spur + 0.26 * n_crag + 0.14 * n_fine

    ang = math.radians(122.0)
    wx_n = (gx - PATCH_CENTER_X) / 950.0
    wy_n = (gy - PATCH_CENTER_Y) / 950.0
    u_r = wx_n * math.cos(ang) + wy_n * math.sin(ang)
    v_r = -wx_n * math.sin(ang) + wy_n * math.cos(ang)
    striation = 0.5 + 0.5 * np.sin((u_r * 7.2 + v_r * 1.5 + n_crag * 2.8 + n_spur * 1.8) * math.tau * 0.42)

    # Restrained Dhauladhar linear RGB palette grounded in Cloud_toching_THe_Mountains.jpg & 22356836830.jpg
    c_valley = np.array([0.078, 0.098, 0.060], dtype=np.float32)
    c_forest_dark = np.array([0.025, 0.042, 0.020], dtype=np.float32)
    c_forest_crown = np.array([0.062, 0.084, 0.038], dtype=np.float32)
    c_meadow_olive = np.array([0.092, 0.106, 0.056], dtype=np.float32)
    c_meadow_straw = np.array([0.148, 0.138, 0.078], dtype=np.float32)
    c_rock_shadow = np.array([0.048, 0.052, 0.060], dtype=np.float32)
    c_rock_mid = np.array([0.118, 0.124, 0.134], dtype=np.float32)
    c_scree_pale = np.array([0.205, 0.200, 0.190], dtype=np.float32)
    c_frost_rim = np.array([0.240, 0.258, 0.285], dtype=np.float32)
    c_snow = np.array([0.680, 0.715, 0.760], dtype=np.float32)
    sky_lin = np.power(np.array([0.57, 0.72, 0.88], dtype=np.float32), 2.2)

    w_forest = np.clip((z_asl - 1350.0) / 550.0, 0.0, 1.0)
    w_meadow = np.clip((z_asl - 2620.0) / 360.0, 0.0, 1.0) * np.clip((3400.0 - z_asl) / 420.0, 0.0, 1.0)
    w_alpine = np.clip((z_asl - 3060.0) / 380.0, 0.0, 1.0)

    canopy_mix = np.clip((0.50 * n_tree + 0.32 * n_fine + 0.18 * n_crag - 0.14) * 1.45, 0.0, 1.0)
    forest_col = c_forest_dark * (1.0 - canopy_mix[..., None]) + c_forest_crown * canopy_mix[..., None]
    meadow_mix = np.clip((0.50 * n_crag + 0.30 * n_fine + 0.20 * n_tree - 0.14) * 1.4, 0.0, 1.0)
    meadow_col = c_meadow_olive * (1.0 - meadow_mix[..., None]) + c_meadow_straw * meadow_mix[..., None]

    meadow_veg_w = w_meadow * np.clip((0.76 - 0.35 * n_spur - 0.22 * slope), 0.0, 1.0)
    rgb = c_valley * (1.0 - w_forest[..., None]) + forest_col * w_forest[..., None]
    rgb = rgb * (1.0 - 0.62 * meadow_veg_w[..., None]) + meadow_col * (0.62 * meadow_veg_w[..., None])

    # Keep oak/fir forest clinging up to ~32 deg (slope 0.62) so nearby gorge walls do NOT bleach bare grey!
    w_steep = np.clip((slope - 0.62) / 0.34, 0.0, 1.0)
    chute_exposure = np.clip(w_steep * (0.45 + 0.55 * fbm_rock) + 0.42 * np.maximum(0.0, concavity) * w_steep, 0.0, 1.0)
    w_rock = np.maximum(w_alpine * np.clip(0.62 + 0.48 * fbm_rock, 0.0, 1.0), chute_exposure * 0.90)

    scree_w = np.clip((0.52 * striation + 0.48 * n_fine + 0.32 * concavity - 0.36) * 1.65, 0.0, 1.0)
    shadow_w = np.clip((0.46 * (1.0 - fbm_rock) + 0.42 * np.maximum(0.0, -concavity) + 0.24 * w_steep - 0.22) * 1.45, 0.0, 1.0)
    rock_col = c_rock_mid * (1.0 - 0.72 * shadow_w[..., None]) + c_rock_shadow * (0.72 * shadow_w[..., None])
    rock_col = rock_col * (1.0 - 0.55 * scree_w[..., None]) + c_scree_pale * (0.55 * scree_w[..., None])
    rgb = rgb * (1.0 - w_rock[..., None]) + rock_col * w_rock[..., None]

    # Sharp couloir-channeled snow vs bare granite arête transition (48 m transition, crisp frost rim)
    north_bias = np.clip(dz_dy * -0.35, -0.15, 0.22)
    couloir_boost = 340.0 * np.maximum(0.0, concavity) - 220.0 * np.maximum(0.0, -concavity)
    snow_thresh = 3940.0 - 220.0 * north_bias - couloir_boost + 180.0 * (0.5 - fbm_rock)
    w_snow_elev = np.clip((z_asl - snow_thresh) / 48.0, 0.0, 1.0)
    w_snow_slope = np.clip((0.92 - slope) / 0.22, 0.0, 1.0)
    w_snow_rib = np.clip((0.50 + 0.62 * (0.55 * n_crag + 0.45 * striation) + 0.48 * concavity - 0.14) * 1.5, 0.0, 1.0)
    snow_raw = np.clip(w_snow_elev * w_snow_slope * w_snow_rib * 1.25, 0.0, 1.0)
    w_snow = snow_raw * snow_raw * (3.0 - 2.0 * snow_raw)
    frost_band = np.clip(4.0 * w_snow * (1.0 - w_snow), 0.0, 1.0) * 0.45
    rgb = rgb * (1.0 - frost_band[..., None]) + c_frost_rim * frost_band[..., None]
    rgb = rgb * (1.0 - w_snow[..., None]) + c_snow * w_snow[..., None]

    # Crisp micro-contrast modulation
    rgb = np.clip(rgb * (0.85 + 0.30 * (0.55 * n_fine + 0.45 * n_tree)[..., None]), 0.012, 0.88)

    # Delayed atmospheric haze (clean below 4.8 km so near flanks retain depth under directional sunlight)
    haze = 0.50 * np.clip((dist - 4800.0) / 20200.0, 0.0, 1.0) ** 1.15
    valley_haze = 0.22 * np.clip((1500.0 - z_asl) / 950.0, 0.0, 1.0) * np.clip((dist - 2400.0) / 4500.0, 0.0, 1.0)
    total_haze = np.clip(haze + valley_haze * (1.0 - haze), 0.0, 0.56)
    rgb = rgb * (1.0 - total_haze[..., None]) + sky_lin * total_haze[..., None]

    srgb = np.clip(np.power(rgb, 1.0 / 2.2) * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(srgb, mode="RGB").save(ALBEDO_V4_PATH, optimize=True)

    # Generate matching 1024x1024 tangent-space crag/foliage normal map aligned directly with UVMap
    h_tex = np.clip(0.36 * fbm_rock + 0.24 * striation + 0.22 * n_fine + 0.18 * (n_tree * (1.0 - w_rock)), 0.0, 1.0)
    h_norm = np.asarray(
        Image.fromarray((h_tex * 255.0).astype(np.uint8), mode="L").resize((normal_size, normal_size), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    dh_du = (np.roll(h_norm, -1, axis=1) - np.roll(h_norm, 1, axis=1)) * 0.5 * 3.2
    dh_dv = (np.roll(h_norm, 1, axis=0) - np.roll(h_norm, -1, axis=0)) * 0.5 * 3.2
    nx, ny = -dh_du, -dh_dv
    nz = np.ones_like(h_norm, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    norm_u8 = np.clip((np.stack([nx * inv_l, ny * inv_l, nz * inv_l], axis=-1) * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(norm_u8, mode="RGB").save(NORMAL_V4_PATH, optimize=True)
    return v4_data


def main() -> None:
    import argparse, sys
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=("v1", "v2", "v3", "v4"), default="v1")
    args = parser.parse_args(sys.argv[1:])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if RESEARCH_DATA.exists():
        dem = json.loads(RESEARCH_DATA.read_text(encoding="utf-8"))
    else:
        dem = fetch_copernicus_extract()

    if args.variant == "v3":
        v3_data = build_v3_radial_uv_mesh_and_albedo(dem, tex_size=2048)
        print("Generated v3:", ALBEDO_V3_PATH.name, ALBEDO_V3_PATH.stat().st_size, "bytes; verts/tris:", v3_data["vertex_count"], v3_data["triangle_count"])
        return

    if args.variant == "v4":
        v4_data = build_v4_crisp_backdrop_data(dem, tex_size=2048, normal_size=1024)
        print("Generated v4:", ALBEDO_V4_PATH.name, ALBEDO_V4_PATH.stat().st_size, "bytes,", NORMAL_V4_PATH.name, NORMAL_V4_PATH.stat().st_size, "bytes")
        return

    if args.variant == "v1" or not ALBEDO_PATH.exists():
        build_albedo_texture(dem, tex_size=1024)
    mesh_payload = build_radial_mesh_data(dem, variant=args.variant)

    print("Variant:", args.variant, "verts/tris:", mesh_payload["vertex_count"], mesh_payload["triangle_count"])
    print("Bounds Blender Z-up (m):", mesh_payload["bounds_blender_z_up_m"])


if __name__ == "__main__":
    main()
