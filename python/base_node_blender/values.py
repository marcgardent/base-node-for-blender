"""What the checker knows of a name or an expression as it checks a graph."""

from dataclasses import dataclass, field

from .schema import Socket


@dataclass
class Out:
    """A node's output. `chosen` is None until `.socket` picks one: the first is used."""
    node: str
    outputs: list
    chosen: Socket | None
    label: str

    @property
    def socket(self):
        return self.chosen or (self.outputs[0] if self.outputs else None)



@dataclass
class Lit:
    value: object
    type: str



@dataclass
class Const(Out):
    """A literal bound to a name: `size = 10`. Its own input node, so the tree keeps the name;
    where only a literal fits (a tuple, a node setting, a menu), its value."""
    lit: Lit = None



@dataclass
class Empty:
    """A zone item with no value, written by its type alone: `cache: Bundle`."""
    type: str



@dataclass
class Typed:
    """An item's value given its type: `height: Float = 1`."""
    value: object
    type: str



@dataclass
class Zone:
    """The zone whose body is being checked."""
    word: str        # repeat, simulate, foreach or closure
    out: object      # its output node
    states: list     # of Socket: what its return may give (repeat, simulate)
    skip: object     # the Skip socket of a simulation
    given: set = field(default_factory=set)  # what the return gave
    outputs: list = field(default_factory=list)  # a foreach's output sockets, once returned



@dataclass
class Sym:
    """A name bound to nothing: an enum value, such as POWER or FACE."""
    name: str



@dataclass
class Flags:
    """A set of enum values, a setting's tuple of names: `mode: (LEFT, RIGHT)`, `mode: ()`."""
    names: tuple

