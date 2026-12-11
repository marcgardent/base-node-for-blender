"""Pieces of the checker's error messages."""


def short_list(items, limit=12):
    items = list(items)
    return ", ".join(items[:limit]) + (", …" if len(items) > limit else "")


def unique_hint(node, what, settings, shown):
    """The error of a setting by position that several settings hold, `settings` sorted by name:
    `AlignEulerToVector: X is a value of axis and of pivot_axis; name it, AlignEulerToVector[axis: X]`."""
    of = " and of ".join([", of ".join(settings[:-1]), settings[-1]]) if len(settings) > 1 else settings[0]
    return f"{node}: {what} of {of}; name it, {node}[{settings[0]}: {shown}]"
