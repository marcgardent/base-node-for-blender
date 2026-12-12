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

/// The expressions an expression holds, in the order of the text: the arguments of a call, the
/// two sides of an operation, the items of a tuple, [`parts`] of a `with` or a `match`.
pub(crate) fn children(e: &Expr) -> Vec<&Expr> {
    match e {
        Expr::Call(c) => c.args.iter().map(|a| &a.value).collect(),
        Expr::Pipe(p) => vec![&*p.left, &*p.call],
        Expr::BinOp(b) => vec![&*b.left, &*b.right],
        Expr::Neg(n) => vec![&*n.value],
        Expr::Not(n) => vec![&*n.value],
        Expr::Cond(c) => vec![&*c.cond, &*c.then, &*c.orelse],
        Expr::Member(m) => vec![&*m.target],
        Expr::Tuple(t) => t.items.iter().collect(),
        Expr::With(_) | Expr::Match(_) => parts(e),
        Expr::Number(_) | Expr::String(_) | Expr::Bool(_) | Expr::Ref(_) => Vec::new(),
    }
}

/// As [`children`], to rewrite them.
pub(crate) fn children_mut(e: &mut Expr) -> Vec<&mut Expr> {
    match e {
        Expr::Call(c) => c.args.iter_mut().map(|a| &mut a.value).collect(),
        Expr::Pipe(p) => vec![&mut *p.left, &mut *p.call],
        Expr::BinOp(b) => vec![&mut *b.left, &mut *b.right],
        Expr::Neg(n) => vec![&mut *n.value],
        Expr::Not(n) => vec![&mut *n.value],
        Expr::Cond(c) => vec![&mut *c.cond, &mut *c.then, &mut *c.orelse],
        Expr::Member(m) => vec![&mut *m.target],
        Expr::Tuple(t) => t.items.iter_mut().collect(),
        Expr::With(_) | Expr::Match(_) => parts_mut(e),
        Expr::Number(_) | Expr::String(_) | Expr::Bool(_) | Expr::Ref(_) => Vec::new(),
    }
}
