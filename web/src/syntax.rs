//! The two syntaxes of a text: `.bn`, and `.pybn` (the same tree in Python's syntax). The view
//! reads either, shows the code in either, and gives the file to download as `.bn`.

use base_node::{BnError, File, Token};
use serde::Serialize;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Syntax {
    Bn,
    Pybn,
}

impl Syntax {
    /// The syntax a text is written in, by its first line of code.
    pub fn of(source: &str) -> Self {
        if base_node::looks_like_pybn(source) {
            Self::Pybn
        } else {
            Self::Bn
        }
    }

    pub fn parse(self, source: &str) -> Result<File, BnError> {
        match self {
            Self::Bn => base_node::parse(source, "view.bn"),
            Self::Pybn => base_node::parse_pybn(source, "view.pybn"),
        }
    }

    /// Its tokens, comments among them.
    pub fn tokens(self, source: &str) -> Result<Vec<Token>, BnError> {
        match self {
            Self::Bn => base_node::tokenize(source, "view.bn", false),
            Self::Pybn => base_node::tokenize_pybn(source, "view.pybn"),
        }
    }

    /// The same text in the other syntax, its comments kept.
    pub fn twin(self, source: &str) -> Result<String, BnError> {
        match self {
            Self::Bn => base_node::bn_to_pybn(source, "view.bn"),
            Self::Pybn => base_node::pybn_to_bn(source, "view.pybn"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn either_syntax_reads_and_turns_into_the_other() {
        let bn = "// head\ngeometry graph g() -> Geometry {\n  return Grid()\n}\n";
        assert_eq!(Syntax::of(bn), Syntax::Bn);
        let py = Syntax::Bn.twin(bn).unwrap();
        assert_eq!(Syntax::of(&py), Syntax::Pybn);
        assert!(
            py.starts_with("# head\n@geometry\ndef g() -> Geometry:"),
            "{py}"
        );
        assert_eq!(Syntax::Pybn.twin(&py).unwrap(), bn);
    }
}
