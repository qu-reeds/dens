"""Core curve geometry: Hobby G2 smooth cubic splines and elliptical calligraphic pen."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class CalligraphicPen:
    """Elliptical broad-nib calligraphic pen.

    `vertical` is the full thickness of a vertical stroke (tangent = (0, 1)).
    `contrast` is thin / thick ratio in (0, 1] (1.0 = monoline).
    `angle_deg` is the nib inclination in degrees in SVG Y-down coordinates
    (negative tilts the thick axis along forward-leaning italic stems).
    """

    vertical: float
    contrast: float = 0.42
    angle_deg: float = -27.5

    def __post_init__(self) -> None:
        t = math.radians(self.angle_deg)
        c, s = math.cos(t), math.sin(t)
        k = math.hypot(c, self.contrast * s)
        a = (self.vertical * 0.5) / max(k, 1e-9)
        b = a * self.contrast
        object.__setattr__(self, "_a", a)
        object.__setattr__(self, "_b", b)
        object.__setattr__(self, "_cx", c)
        object.__setattr__(self, "_cy", s)

    def half_width(self, tx: float, ty: float) -> float:
        """Return half-width perpendicular to unit tangent (tx, ty)."""
        mag = math.hypot(tx, ty)
        if mag < 1e-12:
            return self._a
        tx, ty = tx / mag, ty / mag
        cx, cy = self._cx, self._cy
        return math.hypot(self._a * (tx * cy - ty * cx), self._b * (cx * tx + cy * ty))


@dataclass
class SpineKnot:
    x: float
    y: float
    wl: float = 1.0
    wr: float = 1.0
    point_type: str = "smooth"  # "smooth" | "corner" | "line"
    in_angle_deg: float | None = None
    out_angle_deg: float | None = None
    tension_in: float = 1.0
    tension_out: float = 1.0
    join: str | None = None


@dataclass(frozen=True)
class CubicSeg:
    p0: complex
    p1: complex
    p2: complex
    p3: complex
    is_line: bool = False

    def point(self, t: float) -> complex:
        u = 1.0 - t
        return (u**3) * self.p0 + 3 * (u**2) * t * self.p1 + 3 * u * (t**2) * self.p2 + (t**3) * self.p3

    def points_vec(self, t: np.ndarray) -> np.ndarray:
        u = 1.0 - t
        return (u**3) * self.p0 + 3 * (u**2) * t * self.p1 + 3 * u * (t**2) * self.p2 + (t**3) * self.p3

    def deriv(self, t: float) -> complex:
        u = 1.0 - t
        return 3 * (u**2) * (self.p1 - self.p0) + 6 * u * t * (self.p2 - self.p1) + 3 * (t**2) * (self.p3 - self.p2)

    def deriv_vec(self, t: np.ndarray) -> np.ndarray:
        u = 1.0 - t
        return 3 * (u**2) * (self.p1 - self.p0) + 6 * u * t * (self.p2 - self.p1) + 3 * (t**2) * (self.p3 - self.p2)

    def deriv2(self, t: float) -> complex:
        u = 1.0 - t
        return 6 * u * (self.p2 - 2 * self.p1 + self.p0) + 6 * t * (self.p3 - 2 * self.p2 + self.p1)

    def deriv2_vec(self, t: np.ndarray) -> np.ndarray:
        u = 1.0 - t
        return 6 * u * (self.p2 - 2 * self.p1 + self.p0) + 6 * t * (self.p3 - 2 * self.p2 + self.p1)

    def unit_tangent(self, t: float) -> complex:
        d = self.deriv(t)
        m = abs(d)
        if m > 1e-9:
            return d / m
        # Fallback to chord for degenerate endpoint handles
        chord = self.p3 - self.p0
        cm = abs(chord)
        return chord / cm if cm > 1e-9 else 1 + 0j

    def length(self, n: int = 32) -> float:
        if self.is_line:
            return abs(self.p3 - self.p0)
        ts = np.linspace(0.0, 1.0, n + 1)
        pts = self.points_vec(ts)
        return float(np.abs(np.diff(pts)).sum())


def _wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def hobby_velocity(theta: float, phi: float) -> float:
    """John Hobby's (1986) velocity function (MetaPost / kurbo-curve-fit-stroke).

    Produces exact circular-arc cubic approximations for symmetric arcs and
    reduces smoothly to the 1/3 rule in the small-angle limit.
    """
    st, ct = math.sin(theta), math.cos(theta)
    sp, cp = math.sin(phi), math.cos(phi)
    num = 2.0 + math.sqrt(2.0) * (st - sp / 16.0) * (sp - st / 16.0) * (ct - cp)
    den = 3.0 * (1.0 + 0.5 * (math.sqrt(5.0) - 1.0) * ct + 0.5 * (3.0 - math.sqrt(5.0)) * cp)
    v = num / max(den, 1e-6)
    return min(max(v, 0.15), 4.0)


def _solve_hobby_open_chain(
    zs: Sequence[complex],
    tensions_out: Sequence[float],
    tensions_in: Sequence[float],
    start_angle: float | None = None,
    end_angle: float | None = None,
    curl_start: float = 1.0,
    curl_end: float = 1.0,
) -> list[CubicSeg]:
    """Solve John Hobby's tridiagonal G2 mock-curvature equations on an open chain of points."""
    n = len(zs)
    if n < 2:
        return []
    if n == 2:
        p0, p1 = zs[0], zs[1]
        chord = p1 - p0
        d = abs(chord)
        if d < 1e-9:
            return []
        ang_c = math.atan2(chord.imag, chord.real)
        if start_angle is None and end_angle is None:
            return [CubicSeg(p0, p0 + chord / 3.0, p1 - chord / 3.0, p1, is_line=True)]
        th = _wrap_pi((start_angle if start_angle is not None else ang_c) - ang_c)
        ph = _wrap_pi(ang_c - (end_angle if end_angle is not None else ang_c))
        if start_angle is None:
            th = -ph
        if end_angle is None:
            ph = -th
        r0 = hobby_velocity(th, ph) / max(tensions_out[0], 0.25)
        r1 = hobby_velocity(ph, th) / max(tensions_in[1], 0.25)
        h1 = p0 + (d * r0) * complex(math.cos(ang_c + th), math.sin(ang_c + th))
        h2 = p1 - (d * r1) * complex(math.cos(ang_c - ph), math.sin(ang_c - ph))
        return [CubicSeg(p0, h1, h2, p1, is_line=False)]

    m = n - 1  # number of segments
    chords = [zs[i + 1] - zs[i] for i in range(m)]
    ds = [max(abs(c), 1e-6) for c in chords]
    chord_angs = [math.atan2(c.imag, c.real) for c in chords]
    # Turning angles psi_i at interior knots i = 1..n-2
    psi = [0.0] * n
    for i in range(1, n - 1):
        psi[i] = _wrap_pi(chord_angs[i] - chord_angs[i - 1])

    # Unknowns: theta_i = outgoing tangent angle relative to chord i (for i = 0..n-1; theta_{n-1} is incoming phi_{n-1} negated)
    # Using standard Hobby formulation: solve for theta[0..n-1] where phi[i] = -psi[i+1] - theta[i+1]
    A = np.zeros((n, n), dtype=np.float64)
    rhs = np.zeros(n, dtype=np.float64)

    # Start boundary condition (i = 0):
    # Exact cubic mock curvatures: k(0) ∝ (phi_1 - 2*theta_0)*a0^2, k(1) ∝ (theta_0 - 2*phi_1)*b1^2.
    # Setting k(0) = curl_start * k(1) with phi_1 = -psi[1] - theta_1:
    #   (2*a0^2 + chi*b1^2)*theta_0 + (a0^2 + 2*chi*b1^2)*theta_1 = -(a0^2 + 2*chi*b1^2)*psi[1]
    if start_angle is not None:
        A[0, 0] = 1.0
        rhs[0] = _wrap_pi(start_angle - chord_angs[0])
    else:
        a0 = max(tensions_out[0], 0.25)
        b1 = max(tensions_in[1], 0.25)
        chi = curl_start
        c0 = 2.0 * a0 * a0 + chi * b1 * b1
        c1 = a0 * a0 + 2.0 * chi * b1 * b1
        A[0, 0] = c0
        A[0, 1] = c1
        rhs[0] = -c1 * psi[1]

    # Interior G2 mock-curvature continuity (i = 1..n-2):
    #   (beta_i^2 / d_{i-1}) * (theta_{i-1} - 2*phi_i) = (alpha_i^2 / d_i) * (phi_{i+1} - 2*theta_i)
    # With phi_i = -psi_i - theta_i and phi_{i+1} = -psi_{i+1} - theta_{i+1}:
    #   b*theta_{i-1} + 2*(b + a)*theta_i + a*theta_{i+1} = -2*b*psi_i - a*psi_{i+1}
    # Strictly diagonally dominant positive-definite tridiagonal system -> zero oscillation!
    for i in range(1, n - 1):
        b_coef = (max(tensions_in[i], 0.25) ** 2) / ds[i - 1]
        a_coef = (max(tensions_out[i], 0.25) ** 2) / ds[i]
        A[i, i - 1] = b_coef
        A[i, i] = 2.0 * (b_coef + a_coef)
        A[i, i + 1] = a_coef
        rhs[i] = -2.0 * b_coef * psi[i] - a_coef * psi[i + 1]

    # End boundary condition (i = n - 1): phi_{n-1} = -theta_{n-1}
    # k(1) = curl_end * k(0):
    #   bn^2 * (theta_{n-2} + 2*theta_{n-1}) = chi * an^2 * (-theta_{n-1} - 2*theta_{n-2})
    # => (bn^2 + 2*chi*an^2)*theta_{n-2} + (2*bn^2 + chi*an^2)*theta_{n-1} = 0
    if end_angle is not None:
        A[n - 1, n - 1] = 1.0
        rhs[n - 1] = _wrap_pi(end_angle - chord_angs[m - 1])
    else:
        an = max(tensions_out[n - 2], 0.25)
        bn = max(tensions_in[n - 1], 0.25)
        chi = curl_end
        A[n - 1, n - 2] = bn * bn + 2.0 * chi * an * an
        A[n - 1, n - 1] = 2.0 * bn * bn + chi * an * an
        rhs[n - 1] = 0.0

    thetas = np.linalg.solve(A, rhs)

    segs: list[CubicSeg] = []
    for i in range(m):
        th = float(thetas[i])
        ph = float(-psi[i + 1] - thetas[i + 1]) if i + 1 < n - 1 else float(-thetas[n - 1])
        r0 = hobby_velocity(th, ph) / max(tensions_out[i], 0.25)
        r1 = hobby_velocity(ph, th) / max(tensions_in[i + 1], 0.25)
        d = ds[i]
        ang_c = chord_angs[i]
        h1 = zs[i] + (d * r0) * complex(math.cos(ang_c + th), math.sin(ang_c + th))
        h2 = zs[i + 1] - (d * r1) * complex(math.cos(ang_c - ph), math.sin(ang_c - ph))
        segs.append(CubicSeg(zs[i], h1, h2, zs[i + 1], is_line=False))
    return segs


def solve_hobby_spline(knots: Sequence[SpineKnot]) -> list[CubicSeg]:
    """Fit a piecewise Hobby G2 smooth cubic Bézier spine through `knots`.

    - Any knot with `point_type == "line"` makes the segment starting at that knot a straight line.
    - Any knot with `point_type == "corner"` or explicit `in_angle_deg`/`out_angle_deg` splits the
      Hobby solver cleanly into independent smooth subchains with exact tangent boundary conditions.
    """
    n = len(knots)
    if n < 2:
        return []

    # Split into runs of smooth curve segments vs explicit straight line segments
    segs: list[CubicSeg] = []
    i = 0
    while i < n - 1:
        if knots[i].point_type == "line":
            p0 = complex(knots[i].x, knots[i].y)
            p1 = complex(knots[i + 1].x, knots[i + 1].y)
            segs.append(CubicSeg(p0, p0 + (p1 - p0) / 3.0, p1 - (p1 - p0) / 3.0, p1, is_line=True))
            i += 1
            continue

        # Collect maximal smooth chain [i .. j]
        j = i + 1
        while j < n - 1:
            kj = knots[j]
            if kj.point_type in ("corner", "line") or kj.in_angle_deg is not None or kj.out_angle_deg is not None:
                break
            j += 1

        chain = knots[i : j + 1]
        zs = [complex(k.x, k.y) for k in chain]
        t_out = [k.tension_out for k in chain]
        t_in = [k.tension_in for k in chain]

        # Determine optional start tangent constraint
        s_ang: float | None = None
        if chain[0].out_angle_deg is not None:
            s_ang = math.radians(chain[0].out_angle_deg)
        elif i > 0 and knots[i - 1].point_type == "line" and chain[0].point_type == "smooth":
            # Line-to-curve G1 continuity: inherit straight segment direction!
            prev_vec = complex(chain[0].x - knots[i - 1].x, chain[0].y - knots[i - 1].y)
            if abs(prev_vec) > 1e-6:
                s_ang = math.atan2(prev_vec.imag, prev_vec.real)

        # Determine optional end tangent constraint
        e_ang: float | None = None
        if chain[-1].in_angle_deg is not None:
            e_ang = math.radians(chain[-1].in_angle_deg)
        elif j < n - 1 and chain[-1].point_type == "line":
            # Curve-to-line G1 continuity if next segment is a line and knot isn't marked corner
            next_vec = complex(knots[j + 1].x - chain[-1].x, knots[j + 1].y - chain[-1].y)
            if abs(next_vec) > 1e-6:
                e_ang = math.atan2(next_vec.imag, next_vec.real)

        segs.extend(_solve_hobby_open_chain(zs, t_out, t_in, start_angle=s_ang, end_angle=e_ang))
        i = j

    return segs
