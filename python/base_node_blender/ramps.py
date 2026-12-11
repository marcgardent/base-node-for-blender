"""Ramps and curves a node holds as data, as written: Ramp(…), Curve(…), Curves(c: Curve(…))."""

from ._core import ast
from .schema import CURVE, CURVES, HANDLES, MAPPING_OPTIONS, RAMP, RAMP_OPTIONS


class RampChecker:
    """`error(at, message)` reports."""

    def __init__(self, error):
        self.error = error

    def data_prop(self, node, prop, a):
        """A ramp or the curves of a node, as written: Ramp(…), Curve(…), Curves(c: Curve(…))."""
        if a.name in node.data:
            self.error(a, f"{a.name} given twice")
            return
        value = self.ramp(prop, a.value) if prop.kind == "RAMP" else self.mapping(prop, a.value)
        if value is not None:
            node.data[prop.name] = value

    def ramp(self, prop, v):
        if not (isinstance(v, ast.Call) and v.name == RAMP):
            self.error(v, f"{prop.name} expects {RAMP}((position, color), …)")
            return None
        stops, options = [], {}
        for a in v.args:
            if a.name is None:
                stop = self.ramp_stop(a.value)
                if stop is None:
                    return None
                stops.append(stop)
            elif not self.data_option(a, RAMP, RAMP_OPTIONS, options):
                return None
        if not stops:
            self.error(v, f"a {RAMP} has one stop at least: (position, color)")
            return None
        return {"stops": stops, "options": options}

    def ramp_stop(self, e):
        position = plain_number(e.items[0]) if isinstance(e, ast.Tuple) and len(e.items) == 2 else None
        color = plain_numbers(e.items[1]) if position is not None else None
        if color is None or len(color) not in (3, 4):
            self.error(e, f"a {RAMP} stop is (position, color): (0.5, (1.0, 0.5, 0.0, 1.0))")
            return None
        if not 0.0 <= position <= 1.0:
            self.error(e, f"a {RAMP} stop's position is from 0.0 to 1.0, not {position}")
            return None
        return position, color if len(color) == 4 else (*color, 1.0)

    def mapping(self, prop, v):
        """{"curves": {channel number: points}, "options": …}: one Curve, or Curves by channel."""
        channels = prop.items
        if not channels:
            if not (isinstance(v, ast.Call) and v.name == CURVE):
                self.error(v, f"{prop.name} expects {CURVE}((x, y), …)")
                return None
            options = {}
            points = self.curve(v, options)
            return None if points is None else {"curves": {0: points}, "options": options}
        if not (isinstance(v, ast.Call) and v.name == CURVES):
            self.error(v, f"{prop.name} expects {CURVES}({channels[0]}: {CURVE}((x, y), …), …); "
                          f"channels: {', '.join(channels)}")
            return None
        curves, options = {}, {}
        for a in v.args:
            if a.name in channels:
                if channels.index(a.name) in curves:
                    self.error(a, f"curve '{a.name}' given twice")
                    return None
                if not (isinstance(a.value, ast.Call) and a.value.name == CURVE):
                    self.error(a, f"{a.name} expects {CURVE}((x, y), …)")
                    return None
                points = self.curve(a.value, None)
                if points is None:
                    return None
                curves[channels.index(a.name)] = points
            elif a.name is None:
                self.error(a, f"{CURVES} takes its curves by channel ({', '.join(channels)}): "
                              f"{channels[0]}: {CURVE}(…)")
                return None
            elif not self.data_option(a, CURVES, MAPPING_OPTIONS, options, channels):
                return None
        return {"curves": curves, "options": options}

    def curve(self, c, options):
        """The points of a Curve(…); its settings go to `options`, or are refused when None:
        those of several curves are their Curves'."""
        points = []
        for a in c.args:
            if a.name is not None:
                if options is None:
                    self.error(a, f"'{a.name}' is a setting of the {CURVES}, not of one {CURVE}")
                    return None
                if not self.data_option(a, CURVE, MAPPING_OPTIONS, options):
                    return None
                continue
            e = a.value
            xy = [plain_number(i) for i in e.items[:2]] if isinstance(e, ast.Tuple) and len(e.items) in (2, 3) else []
            handle = e.items[2].name if len(xy) == 2 and len(e.items) == 3 and isinstance(e.items[2], ast.Ref) \
                else "AUTO" if len(xy) == 2 and len(e.items) == 2 else None
            if None in xy or handle not in HANDLES:
                self.error(e, f"a {CURVE} point is (x, y), or (x, y, handle) with handle one of "
                              f"{', '.join(HANDLES)}")
                return None
            points.append((xy[0], xy[1], handle))
        if len(points) < 2:
            self.error(c, f"a {CURVE} has two points at least: (x, y)")
            return None
        return points

    def data_option(self, a, call, known, options, channels=()):
        """One named setting of a Ramp, Curve or Curves into `options`; False on an error."""
        if a.name not in known:
            names = [*channels, *known]
            self.error(a, f"{call} has no setting '{a.name}'; settings: {', '.join(names)}")
            return False
        if a.name in options:
            self.error(a, f"setting '{a.name}' given twice")
            return False
        kind, v = known[a.name], a.value
        if isinstance(kind, tuple):
            value = v.name if isinstance(v, ast.Ref) and v.name in kind else None
        elif kind == "BOOLEAN":
            value = v.value if isinstance(v, ast.Bool) else None
        elif kind == "FLOAT":
            value = plain_number(v)
        else:
            value = plain_numbers(v)
            value = value if value is not None and len(value) == 3 else None
        if value is None:
            what = f"one of {', '.join(kind)}" if isinstance(kind, tuple) else \
                {"BOOLEAN": "true or false", "FLOAT": "a number", "COLOR": "a color (r, g, b)"}[kind]
            self.error(a, f"{a.name} expects {what}")
            return False
        options[a.name] = value
        return True


def plain_number(e):
    """The value of a number written as such, `-0.5` too, else None."""
    if isinstance(e, ast.Neg):
        v = plain_number(e.value)
        return None if v is None else -v
    return float(e.value) if isinstance(e, ast.Number) else None


def plain_numbers(e):
    """The values of a tuple of numbers, else None."""
    if not isinstance(e, ast.Tuple):
        return None
    values = tuple(plain_number(i) for i in e.items)
    return None if None in values else values
