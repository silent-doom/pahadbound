"""Generate a linear distance texture from the exported terrain centerline."""
import json
import math
from pathlib import Path
import struct
import zlib


def build(source: Path, destination: Path, size: int = 1024) -> None:
    data = json.loads(source.read_text())
    grid = data["grid"]
    x_min, x_max = grid["x_min"], grid["x_max"]
    z_min, z_max = -grid["y_max"], -grid["y_min"]
    points = [(p["x"], -p["y"]) for p in data["centerline"]]
    limit = 3.0
    pixels = bytearray([255]) * (size * size)
    dx, dz = (x_max - x_min) / size, (z_max - z_min) / size
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        vx, vz = bx - ax, bz - az
        length_sq = vx * vx + vz * vz
        if length_sq == 0:
            continue
        x0 = max(0, int((min(ax, bx) - limit - x_min) / dx))
        x1 = min(size, int((max(ax, bx) + limit - x_min) / dx) + 1)
        z0 = max(0, int((min(az, bz) - limit - z_min) / dz))
        z1 = min(size, int((max(az, bz) + limit - z_min) / dz) + 1)
        for row in range(z0, z1):
            z = z_min + (row + 0.5) * dz
            for col in range(x0, x1):
                x = x_min + (col + 0.5) * dx
                t = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / length_sq))
                distance = math.hypot(x - ax - t * vx, z - az - t * vz)
                value = min(255, round(distance / limit * 255))
                index = row * size + col
                if value < pixels[index]:
                    pixels[index] = value
    def chunk(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content) & 0xffffffff)
    rows = b"".join(b"\0" + pixels[y * size:(y + 1) * size] for y in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 0, 0, 0, 0)
    destination.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
                            chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    build(root.parent / "assets/terrain/triund_mesh_data.json", root / "terrain/trail_distance.png")
