"""The settings a call writes in brackets: `Math[ADD, use_clamp: true]`, into the node's props."""

import difflib

from ._core import ast, printer
from .hints import short_list, unique_hint
from .ramps import RampChecker
from .schema import NO_VALUE, by_position, enum_settings, holders
from .values import Const, Flags, Lit, Sym

# A type -> the values a node's type setting gives it by, in the order they are tried: a setting names a
# type in its own words, VECTOR for a Switch, FLOAT_VECTOR for a Named Attribute
TYPE_SETTINGS = {"Float": ("FLOAT",), "Int": ("INT", "INT32"), "Bool": ("BOOLEAN",),
                 "Vector": ("VECTOR", "FLOAT_VECTOR"), "Color": ("RGBA", "FLOAT_COLOR"),
                 "Rotation": ("ROTATION", "QUATERNION"), "Matrix": ("MATRIX", "FLOAT4X4"),
                 "String": ("STRING",), "Menu": ("MENU",), "Geometry": ("GEOMETRY",), "Shader": ("SHADER",),
                 "Object": ("OBJECT",), "Collection": ("COLLECTION",), "Material": ("MATERIAL",),
                 "Image": ("IMAGE",), "Texture": ("TEXTURE",), "Font": ("FONT",), "Sound": ("SOUND",),
                 "Scene": ("SCENE",), "Mask": ("MASK",), "Text": ("TEXT",), "Bundle": ("BUNDLE",), "Closure": ("CLOSURE",)}

# Every value a type setting gives a type by
ALL_TYPE_SETTINGS = tuple(x for values in TYPE_SETTINGS.values() for x in values)

# Input nodes whose value is an array the schema does not list among their settings, by bl_idname:
# (the property, whether it holds integers). Written as a setting: Rotation[rotation_euler: (0.1, 0.0, 0.0)]()
VALUE_PROPS = {"FunctionNodeInputRotation": ("rotation_euler", False),
               "FunctionNodeInputVector": ("vector", False),
               "FunctionNodeInputIntVector": ("vector", True)}
# Nodes that hold their value on an output, by bl_idname: (the setting the text names it by, the
# output). Written as a setting: Normal[normal: (0.0, 0.0, 1.0)](). A Value and an RGB node are
# named literals instead: `size = 0.5`, `tint = (1.0, 0.5, 0.0, 1.0)`
OUTPUT_PROPS = {"ShaderNodeNormal": ("normal", "Normal"), "CompositorNodeNormal": ("normal", "Normal")}


class SettingsChecker:
    """`error(at, message)` reports; `eval(e)` is the checker's value of an expression; `bound(name)`
    whether a name holds a value (an input, a statement, a zone's `iteration`); `type_args` = {type
    parameter: its type} in a template's body."""

    def __init__(self, error, eval, bound, type_args):
        self.error = error
        self.eval = eval
        self.bound = bound
        self.type_args = type_args
        self.ramps = RampChecker(error)

    def check(self, c, spec, node):
        """The settings a call writes in brackets, into node.props and node.data: `Math[ADD,
        use_clamp: true]`. A setting by position is an enum value: it goes to the one enum setting of
        the node that holds it (a template's type to the one that has a value for it), whatever their
        order (positional_setting). The others are named."""
        given = set()
        value = None
        names = setting_names(spec)
        for s in c.settings:
            v = self.setting_value(s)
            if v is None:
                continue
            if s.name is None:
                prop = self.positional_setting(c, spec, s, v)
                if prop is None:
                    continue
                name = prop.name
            else:
                name = s.name
            if name in given:
                self.error(s, f"setting '{name}' given twice")
                continue
            given.add(name)
            if name in spec.data:
                self.ramps.data_prop(node, spec.data[name], s)
            elif name in spec.props:
                self.prop(node, spec.props[name], v, s, c.name)
            elif spec.bl_idname in VALUE_PROPS and VALUE_PROPS[spec.bl_idname][0] == name:
                value = (v, s)
            elif spec.bl_idname in OUTPUT_PROPS and OUTPUT_PROPS[spec.bl_idname][0] == name:
                if isinstance(v, Lit) and isinstance(v.value, tuple) and len(v.value) == 3:
                    node.out_values[OUTPUT_PROPS[spec.bl_idname][1]] = v.value
                else:
                    self.error(s, f"{name} expects 3 numbers: {name}: (0.0, 0.0, 1.0)")
            else:
                close = difflib.get_close_matches(name, names, 1)
                hint = f"; did you mean {close[0]}?" if close else ""
                listed = f"; settings: {short_list(names)}" if names else ": it has none"
                self.error(s, f"{c.name} has no setting '{name}'{hint}{listed}")
        if value is not None:
            # Once its dimensions are set: they make the array that holds it
            self.value_prop(spec, node, *value)

    def setting_value(self, s):
        """What a setting holds, as the checker sees it: Lit, Sym (an enum value, a template's type,
        `_`), or the ast.Call of a ramp or curves. None after an error."""
        v = s.value
        if isinstance(v, ast.Ref):
            if self.bound(v.name):
                # A name only the zone or the checker knows holds a value: `iteration`, `index`
                self.error(v, f"'{v.name}' holds a value, and no wire feeds a setting: "
                              "give it in the parentheses, Name[SETTING](input: value)")
                return None
            return Sym(v.name)
        if isinstance(v, ast.Call):
            return v
        if isinstance(v, ast.Tuple) and all(isinstance(i, (ast.Ref, ast.String)) for i in v.items) \
                and not any(isinstance(i, ast.Ref) and self.bound(i.name) for i in v.items):
            return Flags(tuple(i.name if isinstance(i, ast.Ref) else i.value for i in v.items))
        return self.eval(v)

    def positional_setting(self, c, spec, s, v):
        """The enum setting a setting given by position goes to, or None after an error: the one that
        holds its value (schema.by_position), a template's type to the one that has a value for it.
        A value two settings hold is named, whatever Blender's order of them."""
        enums = enum_settings(spec)
        if isinstance(v, Sym) and v.name in self.type_args:
            t = self.type_args[v.name]
            found = by_position(enums, TYPE_SETTINGS.get(t, ()))
            if found is not None:
                return spec.props[found]
            several = holders(enums, TYPE_SETTINGS.get(t, ()))
            if several:
                self.error(s, unique_hint(c.name, f"{v.name} is {t}, a value", several, v.name))
                return None
            # None has a value for it: the one setting of a type says so, `NamedAttribute has no data_type for Matrix`
            typed = holders(enums, ALL_TYPE_SETTINGS)
            if len(typed) != 1:
                self.error(s, f"{v.name} is {t}: {c.name} has no setting " + ("for " + t if typed else "of a type"))
                return None
            return spec.props[typed[0]]
        word = v.name if isinstance(v, Sym) and v.name != NO_VALUE else \
            v.value if isinstance(v, Lit) and v.type == "String" else None
        if word is None:
            names = setting_names(spec)
            self.error(s, f"{c.name}: a setting by position is an enum value; name the others, "
                          f"{c.name}[{names[0] if names else 'name'}: …]")
            return None
        found = by_position(enums, word)
        if found is not None:
            return spec.props[found]
        several = holders(enums, word)
        if several:
            shown = word if isinstance(v, Sym) else printer.expr(s.value)
            self.error(s, unique_hint(c.name, f"{shown} is a value", several, shown))
            return None
        values = [x for items in enums.values() for x in items]
        close = difflib.get_close_matches(word, values, 1)
        hint = f"; did you mean {close[0]}?" if close else ""
        listed = f"; settings: {short_list(list(enums))}" if enums else ""
        self.error(s, f"no setting of {c.name} takes {word}{hint}{listed}")
        return None

    def prop(self, node, prop, v, a, owner=None):
        if isinstance(v, Const):
            v = v.lit
        if prop.kind == "ENUM" and isinstance(v, Sym) and v.name in self.type_args:
            value = self.type_setting(v, prop, a, owner or "the node")
            if value is not None:
                node.props[prop.name] = value
            return
        if prop.kind == "ENUM":
            value = v.name if isinstance(v, Sym) else v.value if isinstance(v, Lit) and v.type == "String" else None
            if value is None:
                self.error(a, f"{prop.name} expects a value like {prop.items[0] if prop.items else 'MODE'}")
                return
            if prop.items and value not in prop.items:
                close = difflib.get_close_matches(value, prop.items, 1)
                hint = f"; did you mean {close[0]}?" if close else ""
                self.error(a, f"{prop.name}: unknown {value}{hint}; values: {short_list(prop.items)}")
                return
        elif prop.kind == "ENUM_FLAG":
            if not isinstance(v, Flags):
                example = prop.items[0] if prop.items else "MODE"
                self.error(a, f"{prop.name} is a set of values, in parentheses: {prop.name}: ({example},)")
                return
            unknown = [x for x in v.names if prop.items and x not in prop.items]
            if unknown:
                close = difflib.get_close_matches(unknown[0], prop.items, 1)
                hint = f"; did you mean {close[0]}?" if close else ""
                self.error(a, f"{prop.name}: unknown {unknown[0]}{hint}; values: {short_list(prop.items)}")
                return
            if len(set(v.names)) < len(v.names):
                self.error(a, f"{prop.name}: a value given twice")
                return
            value = tuple(x for x in prop.items if x in v.names) if prop.items else v.names
        elif prop.kind == "BOOLEAN" and isinstance(v, Lit) and v.type == "Bool":
            value = v.value
        elif prop.kind == "INT" and isinstance(v, Lit) and v.type == "Int":
            value = v.value
        elif prop.kind == "FLOAT" and isinstance(v, Lit) and v.type in ("Int", "Float"):
            value = float(v.value)
        elif prop.kind in ("STRING", "ID") and isinstance(v, Lit) and v.type == "String":
            value = v.value
        elif prop.kind == "ID" and isinstance(v, Sym) and v.name == NO_VALUE:
            value = None  # no datablock: a Font node left without its font
        elif prop.kind == "ID":
            self.error(a, f'{prop.name} expects a datablock name ({prop.datablock or "ID"}): "Name"')
            return
        else:
            self.error(a, f"{prop.name} expects a {prop.kind.lower()} value")
            return
        node.props[prop.name] = value

    def type_setting(self, v, prop, a, owner):
        """`Mix[data_type: T]` in a template's body: the value of the setting for T's type, or None."""
        t = self.type_args[v.name]
        values = TYPE_SETTINGS.get(t, ())
        chosen = next((x for x in values if not prop.items or x in prop.items), None)
        if chosen is None:
            self.error(a, f"{v.name} is {t}: {owner} has no {prop.name} for {t}; "
                          f"values: {short_list(prop.items)}")
        return chosen

    def value_prop(self, spec, node, v, a):
        """`Rotation[rotation_euler: (0.1, 0.0, 0.0)]()`, `Vector[vector: (1.0, 2.0, 3.0, 4.0)]()`: the value
        of an input node that no literal makes, a tuple of as many numbers as the node holds. A Vector's
        vector_dimensions follow the tuple, unless written."""
        prop, integers = VALUE_PROPS[spec.bl_idname]
        if isinstance(v, Const):
            v = v.lit
        if not (isinstance(v, Lit) and isinstance(v.value, tuple)):
            self.error(a, f"{prop} expects a tuple of numbers")
            return
        value = v.value
        if "vector_dimensions" in spec.props:
            size = node.props.setdefault("vector_dimensions", len(value))
            if not isinstance(size, int) or size != len(value):
                self.error(a, f"{prop} expects {size} numbers (vector_dimensions), receives {len(value)}")
                return
        elif len(value) != 3:
            self.error(a, f"{prop} expects 3 numbers, receives {len(value)}")
            return
        if integers:
            if any(x != int(x) for x in value):
                self.error(a, f"{prop} expects whole numbers")
                return
            value = tuple(int(x) for x in value)
        node.props[prop] = value


def type_setting(t, items):
    """The value of a node's type setting, among `items`, that gives it the type t; None if none does."""
    return next((v for v in TYPE_SETTINGS.get(t, ()) if v in items), None)


def setting_names(spec):
    """The settings of a node, in Blender's order: its properties, ramps and curves, and the value an
    input node holds in an array (VALUE_PROPS)."""
    held = [VALUE_PROPS[spec.bl_idname][0]] if spec.bl_idname in VALUE_PROPS else []
    held += [OUTPUT_PROPS[spec.bl_idname][0]] if spec.bl_idname in OUTPUT_PROPS else []
    return [*spec.props, *spec.data, *held]
