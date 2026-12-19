"""Inspect approach points in metres. This example has no robot connection."""
from math import cos, isclose, isfinite, pi, sin


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def validate_rotation(r):
    if len(r) != 3 or any(len(row) != 3 for row in r):
        raise ValueError("expected a 3 x 3 rotation")
    for i, v in enumerate(r):
        for j, w in enumerate(r):
            if not isclose(dot(v, w), float(i == j), abs_tol=1e-7):
                raise ValueError("rotation must have orthonormal rows")
    a, b, c = r
    cross = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    if not isclose(dot(cross, c), 1, abs_tol=1e-7):
        raise ValueError("expected a right-handed frame")


def candidates(target, rotation, *, side, diagonal_rise, base_lift, min_z):
    """Return labelled points, not an execution order or a collision test."""
    validate_rotation(rotation)
    lengths = (side, diagonal_rise, base_lift)
    if (len(target) != 3 or not all(map(isfinite, (*target, *lengths, min_z)))
            or min(lengths) <= 0 or target[2] < min_z):
        raise ValueError("invalid geometry or target below the height limit")

    def local(offset):
        x, y, z = (t + dot(axis, offset) for t, axis in zip(target, rotation))
        return x, y, max(z, min_z)

    return {"target": tuple(target),
            "diagonal": local((side, 0, diagonal_rise)),
            "side": local((side, 0, 0)),
            "above": (target[0], target[1], target[2] + base_lift)}


def yaw(angle):
    c, s = cos(angle), sin(angle)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


if __name__ == "__main__":
    for angle in (0, pi/2):
        print(f"Yaw {angle*180/pi:.0f} degrees, synthetic positions in mm")
        points = candidates((.36, .15, .22), yaw(angle), side=.04, diagonal_rise=.08,
                            base_lift=.12, min_z=.16)
        for name, point in points.items():
            print(f"  {name:9}", tuple(round(x*1000) for x in point))
