//! The expressions a `with` or a `match` holds, for the walks of this crate. A check reads a text
//! lowered (`crate::records`): a walk meets one only where it could not be lowered, an error.

use base_node::ast::Expr;

/// The value a `with` copies and the fields it writes, or the subject of a `match` and the value of
/// each case. None for any other expression.
pub(crate) fn parts(e: &Expr) -> Vec<&Expr> {
    match e {
        Expr::With(w) => std::iter::once(&*w.target)
            .chain(w.fields.iter().map(|f| &f.value))
            .collect(),
        Expr::Match(m) => std::iter::once(&*m.subject)
            .chain(m.cases.iter().map(|c| &c.value))
            .collect(),
        _ => Vec::new(),
    }
}

/// As [`parts`], to rewrite them.
pub(crate) fn parts_mut(e: &mut Expr) -> Vec<&mut Expr> {
    match e {
        Expr::With(w) => std::iter::once(&mut *w.target)
            .chain(w.fields.iter_mut().map(|f| &mut f.value))
            .collect(),
        Expr::Match(m) => std::iter::once(&mut *m.subject)
            .chain(m.cases.iter_mut().map(|c| &mut c.value))
            .collect(),
        _ => Vec::new(),
    }
}
