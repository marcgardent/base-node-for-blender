"""The core of the language (python/base_node), as this library finds it.

Installed, the core is the package `base_node` beside this one. Inside the Blender add-on both are
sub-packages of the extension, which may add no top-level module: the core is then `lang`, beside
this library. The other modules of the library take what they use of the core from here.

A text is read in the spelling its file name says: a `.bny`, Base Node's Pythonic spelling, or a
`.bn` (`syntax_of`). `parse`, `format_source` and `read_head` here choose it so, for the whole library.
"""

if "." in __package__:
    from ..lang import (EDITION, MAX_HEIGHT, MAX_NESTING, MAX_SOURCE_BYTES, BnError, Diagnostic, ast, colors,
                        printer, syntax_of, to_source, tokenize, too_deep)
    from ..lang import format_source as _format_source
    from ..lang import parse as _parse
    from ..lang.header import Header as CoreHeader
    from ..lang.header import read_head as _read_head
    from ..lang.header import unquote, unquoted
    from ..lang.names import RESERVED, goes_on_name, is_bare, is_word, key, snake, starts_name
    from ..lang.parser import WORDS
    from ..lang.lexer import lex
    from ..lang.bny import blocks
else:
    from base_node import (EDITION, MAX_HEIGHT, MAX_NESTING, MAX_SOURCE_BYTES, BnError, Diagnostic, ast, colors,
                           printer, syntax_of, to_source, tokenize, too_deep)
    from base_node import format_source as _format_source
    from base_node import parse as _parse
    from base_node.header import Header as CoreHeader
    from base_node.header import read_head as _read_head
    from base_node.header import unquote, unquoted
    from base_node.names import RESERVED, goes_on_name, is_bare, is_word, key, snake, starts_name
    from base_node.parser import WORDS
    from base_node.lexer import lex
    from base_node.bny import blocks


def parse(source, filename="<text>", syntax=None):
    """The tree of a text, read in the spelling of its file name unless `syntax` says it."""
    return _parse(source, filename, syntax or syntax_of(filename))


def format_source(source, filename="<text>", edit=None, syntax=None, to=None):
    """The canonical text of a source in the spelling of its file name, or `syntax`; printed in `to`,
    by default that same spelling."""
    return _format_source(source, filename, edit, syntax or syntax_of(filename), to)


def read_head(source, filename="<text>", targets=(), extra=(), syntax=None):
    """The head of a text, its directives the comments of the spelling of its file name."""
    return _read_head(source, filename, targets, extra, syntax or syntax_of(filename))
