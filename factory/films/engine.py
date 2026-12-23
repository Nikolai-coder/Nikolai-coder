"""Meshes, lights and a canvas on top of raster.c.

World axes: x right, y up, z away from the camera. Colours are 0..1 floats in
display space, the way a PS2 would have blended them.
"""

from __future__ import annotations

import ctypes
import math
import pathlib
import subprocess

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
OPAQUE, CUTOUT, ADD, ALPHA = range(4)

LIBRARY = HERE / "raster.so"
_f = ctypes.POINTER(ctypes.c_float)


class _Target(ctypes.Structure):
    _fields_ = [("rgb", _f), ("depth", _f), ("back", _f), ("w", ctypes.c_int), ("h", ctypes.c_int),
                ("fx", ctypes.c_float), ("fy", ctypes.c_float), ("cx", ctypes.c_float), ("cy", ctypes.c_float),
                ("near", ctypes.c_float), ("fog_start", ctypes.c_float), ("fog_density", ctypes.c_float)]


def _load() -> ctypes.CDLL:
    """Compile raster.c when it is newer than the library, then open it."""
    source = HERE / "raster.c"
    if not LIBRARY.exists() or LIBRARY.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-shared", "-fPIC",
                        "-o", str(LIBRARY), str(source), "-lm"], check=True)
    lib = ctypes.CDLL(str(LIBRARY))
    lib.draw.argtypes = [ctypes.POINTER(_Target), _f, ctypes.c_int, _f, ctypes.c_int, ctypes.c_int,
                         ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float]
    return lib


_lib = _load()


def _ptr(array: np.ndarray):
    return array.ctypes.data_as(_f)


def rgb(code: str, alpha: float = 1.0) -> np.ndarray:
    code = code.lstrip("#")
    return np.array([int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [alpha], np.float32)


def vec(*v: float) -> np.ndarray:
    return np.array(v, np.float32)


# -- transforms ---------------------------------------------------------------

def rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)


def ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)


def rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)


# -- meshes -------------------------------------------------------------------

class Mesh:
    """A triangle soup: positions, normals, uvs, colours, emission."""

    def __init__(self, p, c, u=None, nrm=None, e=0.0):
        self.p = np.asarray(p, np.float32).reshape(-1, 3, 3)
        k = len(self.p)
        c = np.asarray(c, np.float32)
        self.c = np.broadcast_to(c.reshape((-1, 1, 4)) if c.ndim == 2 else c, (k, 3, 4)).copy() \
            if c.ndim < 3 else c.copy()
        self.u = np.zeros((k, 3, 2), np.float32) if u is None else np.asarray(u, np.float32).reshape(k, 3, 2)
        self.e = np.broadcast_to(np.asarray(e, np.float32), (k,)).copy()
        if nrm is None:
            nrm = np.cross(self.p[:, 1] - self.p[:, 0], self.p[:, 2] - self.p[:, 0])
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
            nrm = np.repeat(nrm[:, None], 3, 1)
        self.n = np.asarray(nrm, np.float32).reshape(k, 3, 3)

    def copy(self) -> "Mesh":
        return Mesh(self.p.copy(), self.c.copy(), self.u.copy(), self.n.copy(), self.e.copy())

    def move(self, rot=None, t=(0, 0, 0), s=1.0, pivot=(0, 0, 0)) -> "Mesh":
        """Scale, rotate about ``pivot``, then translate. Returns a new mesh."""
        out = self.copy()
        pivot = np.asarray(pivot, np.float32)
        s = np.broadcast_to(np.asarray(s, np.float32), (3,))
        out.p = (out.p - pivot) * s
        if not np.allclose(s, s[0]):
            out.n = out.n / np.where(s == 0, 1, s)
            out.n /= np.maximum(np.linalg.norm(out.n, axis=2, keepdims=True), 1e-9)
        if rot is not None:
            out.p = out.p @ rot.T
            out.n = out.n @ rot.T
        out.p = out.p + pivot + np.asarray(t, np.float32)
        return out

    def bend(self, fn) -> "Mesh":
        """Apply ``fn(points Nx3) -> points`` and rebuild flat normals from the result."""
        out = self.copy()
        out.p = fn(out.p.reshape(-1, 3)).reshape(-1, 3, 3).astype(np.float32)
        return out

    def outward(self, centre) -> "Mesh":
        """Turn every face so that its normal points away from ``centre``."""
        mid = self.p.mean(1) - np.asarray(centre, np.float32)
        flip = (self.n[:, 0] * mid).sum(1) < 0
        self.n[flip] *= -1
        return self

    def smooth(self, limit: float = 60.0) -> "Mesh":
        """Average normals of coincident corners whose faces differ by less than ``limit`` degrees."""
        key = np.round(self.p.reshape(-1, 3), 3)
        _, idx = np.unique(key, axis=0, return_inverse=True)
        idx = idx.reshape(-1)
        area = np.cross(self.p[:, 1] - self.p[:, 0], self.p[:, 2] - self.p[:, 0])
        area = np.linalg.norm(area, axis=1)
        flat = self.n.reshape(-1, 3)
        weight = np.repeat(area, 3)
        order = np.argsort(idx, kind="stable")
        starts = np.searchsorted(idx[order], np.arange(idx.max() + 2))
        cos = math.cos(math.radians(limit))
        out = flat.copy()
        for g in range(len(starts) - 1):
            group = order[starts[g]:starts[g + 1]]
            nn = flat[group]
            close = (nn @ nn.T) > cos
            acc = (close * weight[group][None]) @ nn
            out[group] = acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-9)
        self.n = out.reshape(-1, 3, 3)
        return self


def join(*meshes) -> Mesh:
    meshes = [m for m in meshes if m is not None and len(m.p)]
    return Mesh(np.concatenate([m.p for m in meshes]), np.concatenate([m.c for m in meshes]),
                np.concatenate([m.u for m in meshes]), np.concatenate([m.n for m in meshes]),
                np.concatenate([m.e for m in meshes]))


QUAD_UV = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)


def quads(q, c, uv=None, e=0.0) -> Mesh:
    """``q`` is (n,4,3); corners in order. ``c`` one colour, one per quad, or one per corner."""
    q = np.asarray(q, np.float32).reshape(-1, 4, 3)
    k = len(q)
    c = np.asarray(c, np.float32)
    if c.ndim == 1:
        c = np.broadcast_to(c, (k, 4, 4))
    elif c.ndim == 2 and c.shape[0] == k and k != 4:
        c = np.broadcast_to(c[:, None], (k, 4, 4))
    elif c.ndim == 2:
        c = np.broadcast_to(c[None], (k, 4, 4)) if c.shape[0] == 4 else np.broadcast_to(c[:, None], (k, 4, 4))
    uv = QUAD_UV if uv is None else np.asarray(uv, np.float32)
    if uv.ndim == 2:
        uv = np.broadcast_to(uv, (k, 4, 2))
    pick = [0, 1, 2, 0, 2, 3]
    return Mesh(q[:, pick].reshape(-1, 3, 3), c[:, pick].reshape(-1, 3, 4), uv[:, pick].reshape(-1, 3, 2),
                e=np.repeat(np.broadcast_to(np.asarray(e, np.float32), (k,)), 2))


def box(x0, y0, z0, x1, y1, z1, c, e=0.0, skip="") -> Mesh:
    """Axis-aligned box. ``skip`` names faces to leave out: f(ront) b(ack) l r t(op) u(nder)."""
    v = lambda x, y, z: (x, y, z)
    faces = {
        "f": [v(x0, y1, z0), v(x1, y1, z0), v(x1, y0, z0), v(x0, y0, z0)],
        "b": [v(x1, y1, z1), v(x0, y1, z1), v(x0, y0, z1), v(x1, y0, z1)],
        "l": [v(x0, y1, z1), v(x0, y1, z0), v(x0, y0, z0), v(x0, y0, z1)],
        "r": [v(x1, y1, z0), v(x1, y1, z1), v(x1, y0, z1), v(x1, y0, z0)],
        "t": [v(x0, y1, z1), v(x1, y1, z1), v(x1, y1, z0), v(x0, y1, z0)],
        "u": [v(x0, y0, z0), v(x1, y0, z0), v(x1, y0, z1), v(x0, y0, z1)],
    }
    mesh = quads([f for key, f in faces.items() if key not in skip], c, e=e)
    return mesh.outward(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def loft(rings, c, close_start=True, close_end=True, e=0.0) -> Mesh:
    """Skin consecutive rings of equal point count. ``c`` is one colour or one per band."""
    rings = [np.asarray(r, np.float32) for r in rings]
    k = len(rings[0])
    c = np.asarray(c, np.float32)
    parts = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        j = (np.arange(k) + 1) % k
        q = np.stack([a, a[j], b[j], b], 1)
        parts.append(quads(q, c if c.ndim == 1 else c[i], e=e).outward((a.mean(0) + b.mean(0)) / 2))
    for flag, ring, ci, other in ((close_start, rings[0], 0, rings[1]), (close_end, rings[-1], -1, rings[-2])):
        if flag:
            mid = ring.mean(0)
            j = (np.arange(k) + 1) % k
            tri = np.stack([np.broadcast_to(mid, ring.shape), ring, ring[j]], 1)
            parts.append(Mesh(tri, c if c.ndim == 1 else c[ci], e=e).outward(other.mean(0)))
    return join(*parts)


def ring(cx, cy, cz, rx_, rz_, sides=10, phase=0.0) -> np.ndarray:
    """Horizontal ellipse."""
    a = np.arange(sides) / sides * math.tau + phase
    return np.stack([cx + rx_ * np.sin(a), np.full(sides, cy), cz - rz_ * np.cos(a)], 1).astype(np.float32)


def tube(path, radii, c, sides=6, up=(0, 0, 1), e=0.0) -> Mesh:
    """Sweep a regular polygon along ``path``."""
    path = np.asarray(path, np.float32)
    radii = np.broadcast_to(np.asarray(radii, np.float32), (len(path),))
    tangent = np.gradient(path, axis=0)
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)
    rings = []
    ref = np.asarray(up, np.float32)
    for p, t, r in zip(path, tangent, radii):
        side = np.cross(t, ref)
        side /= max(np.linalg.norm(side), 1e-9)
        top = np.cross(side, t)
        a = np.arange(sides) / sides * math.tau + math.pi / sides
        rings.append(p + r * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * top))
    return loft(rings, c, e=e)


def disc(cx, cy, cz, r, c, sides=12, e=0.0, inner=0.0) -> Mesh:
    """Disc (or annulus) facing the camera."""
    a = np.arange(sides + 1) / sides * math.tau
    o = np.stack([cx + r * np.cos(a), cy + r * np.sin(a), np.full(sides + 1, cz)], 1)
    i = np.stack([cx + inner * np.cos(a), cy + inner * np.sin(a), np.full(sides + 1, cz)], 1)
    m = quads(np.stack([i[:-1], o[:-1], o[1:], i[1:]], 1), c, e=e)
    m.n[:] = (0, 0, -1)
    return m


# -- light ---------------------------------------------------------------------

class Light:
    """Directional when ``at`` is None, otherwise a point light with radius ``reach``."""

    def __init__(self, colour, power=1.0, towards=None, at=None, reach=6.0):
        self.colour = np.asarray(colour, np.float32)[:3] * power
        self.dir = None if towards is None else np.asarray(towards, np.float32) / np.linalg.norm(towards)
        self.at = None if at is None else np.asarray(at, np.float32)
        self.reach = reach


def lit(mesh: Mesh, lights, ambient, eye=None) -> np.ndarray:
    """Vertex colours after lighting, (n,3,4). Faces are treated as two-sided when ``eye`` is given."""
    nrm = mesh.n
    if eye is not None:
        away = ((mesh.p.mean(1) - np.asarray(eye, np.float32)) * nrm.mean(1)).sum(1) > 0
        nrm = np.where(away[:, None, None], -nrm, nrm)
    total = np.zeros(mesh.p.shape, np.float32)
    ambient = np.asarray(ambient, np.float32)
    if ambient.ndim == 2:  # hemisphere: ground, sky
        k = nrm[..., 1:2] * 0.5 + 0.5
        total += ambient[0][:3] * (1 - k) + ambient[1][:3] * k
    else:
        total += ambient[:3]
    for light in lights:
        if light.at is None:
            d = np.maximum((nrm * -light.dir).sum(-1, keepdims=True), 0)
            total += light.colour * d
        else:
            to = light.at - mesh.p
            dist = np.linalg.norm(to, axis=-1, keepdims=True)
            d = np.maximum((nrm * to / np.maximum(dist, 1e-6)).sum(-1, keepdims=True), 0) * 0.85 + 0.15
            fall = np.maximum(1 - dist / light.reach, 0) ** 2
            total += light.colour * d * fall
    out = mesh.c.copy()
    e = mesh.e[:, None, None]
    out[..., :3] = mesh.c[..., :3] * (total * (1 - e) + e)
    return out


# -- canvas ---------------------------------------------------------------------

class Canvas:
    def __init__(self, w: int, h: int, focal: float, cx=None, cy=None):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), np.float32)
        self.depth = np.zeros((h, w), np.float32)
        self.back = np.zeros((h, w, 3), np.float32)
        self.t = _Target(_ptr(self.rgb), _ptr(self.depth), _ptr(self.back), w, h, focal, focal,
                         w / 2 if cx is None else cx, h / 2 if cy is None else cy, 0.35, 30.0, 0.0)
        self.eye = vec(0, 0, 0)
        self.basis = np.eye(3, dtype=np.float32)

    def look(self, eye, target, roll=0.0) -> None:
        self.eye = np.asarray(eye, np.float32)
        f = np.asarray(target, np.float32) - self.eye
        f /= np.linalg.norm(f)
        r = np.cross(vec(0, 1, 0), f)
        r /= np.linalg.norm(r)
        u = np.cross(f, r)
        if roll:
            r, u = r * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - r * math.sin(roll)
        self.basis = np.stack([r, u, f]).astype(np.float32)

    def fog(self, start: float, density: float) -> None:
        self.t.fog_start, self.t.fog_density = start, density

    def begin(self, sky: np.ndarray) -> None:
        self.back[:] = sky
        self.rgb[:] = sky
        self.depth[:] = 0

    def draw(self, mesh: Mesh, colours=None, tex=None, blend=OPAQUE, ztest=True, zwrite=None, bias=0.0,
             view=False) -> None:
        """Rasterize. ``view=True`` means the mesh is already in camera space."""
        if mesh is None or not len(mesh.p):
            return
        k = len(mesh.p)
        v = np.empty((k, 3, 9), np.float32)
        v[..., :3] = mesh.p if view else (mesh.p - self.eye) @ self.basis.T
        v[..., 3:5] = mesh.u
        v[..., 5:9] = mesh.c if colours is None else colours
        if zwrite is None:
            zwrite = blend in (OPAQUE, CUTOUT)
        th, tw = (tex.shape[:2] if tex is not None else (0, 0))
        tex = None if tex is None else np.ascontiguousarray(tex, np.float32)
        _lib.draw(ctypes.byref(self.t), _ptr(v), k, None if tex is None else _ptr(tex), tw, th, blend,
                  int(ztest), int(zwrite), bias)

    def project(self, p) -> tuple[float, float, float]:
        q = self.basis @ (np.asarray(p, np.float32) - self.eye)
        return self.t.cx + self.t.fx * q[0] / q[2], self.t.cy - self.t.fy * q[1] / q[2], q[2]

    def sprite(self, at, size, colour, tex, blend=ADD, ztest=True, view=False, spin=0.0) -> None:
        """Camera-facing quad. ``size`` is half-width (and half-height) in world units."""
        q = np.asarray(at, np.float32) if view else self.basis @ (np.asarray(at, np.float32) - self.eye)
        sx, sy = (size, size) if np.isscalar(size) else size
        c, s = math.cos(spin), math.sin(spin)
        corners = [(-sx, sy), (sx, sy), (sx, -sy), (-sx, -sy)]
        pts = [(q[0] + x * c - y * s, q[1] + x * s + y * c, q[2]) for x, y in corners]
        self.draw(quads([pts], colour, e=1), tex=tex, blend=blend, ztest=ztest, view=True)
