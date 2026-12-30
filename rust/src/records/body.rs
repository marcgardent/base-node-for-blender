//! The statements of a graph, lowered: each expression rewritten into the nodes its value builds,
//! with the Shape of that value.

use std::collections::{HashMap, HashSet};
use std::rc::Rc;

use base_node::ast::{
    key, Arg, Assign, AssignValue, BodyCall, Call, Cond, EnumCase, Expr, Match, MatchCase, Member,
    NamelessGraph, Param, Pipe, ReturnValue, Stmt, TypeDecl, With,
};

use super::interface::{interface, Port, Signature};
use super::nodes::{attribute_type, is_no_value, item_type, relocated, At};
use super::scope::{case_names, field_names, Found, Kind, Scope, Shape, CASE};

/// The names a `match` case binds: each the read of a field of its subject, with its Shape.
pub(super) type Bindings = HashMap<String, (Expr, Found)>;

/// The graphs a call may name, by the name it writes: the file's and those its uses import.
pub(super) type Signatures = HashMap<String, Rc<Signature>>;

/// Where a name holding a record (or an enum with fields) is bound: its fields are read through
/// one Separate Bundle, placed right after the statement that binds it.
#[derive(Clone)]
struct Site {
    /// The block it is bound in, by its number in the order a walk meets the blocks
    block: usize,
    /// The statement of the block that binds it; none for an input or a state: first in the block
    after: Option<usize>,
    name: String,
    at: At,
    shape: Shape,
    /// The name of its Separate Bundle, once a field is read
    hidden: Option<String>,
}

pub(super) struct Body<'a> {
    scope: &'a mut Scope,
    /// The kind of the graph: that of the graphs with no name it holds
    kind: &'a str,
    outputs: &'a [Port],
    signatures: &'a Signatures,
    /// The Shape of what each name holds
    shapes: HashMap<String, Found>,
    /// The Site of each name holding a value with fields, scoped as the names are
    sites: HashMap<String, usize>,
    every_site: Vec<Site>,
    /// The Sites whose fields are read, in the order they are first read
    placed: Vec<usize>,
    /// The names given to Separate Bundles
    hidden: HashSet<String>,
    /// The blocks met so far
    blocks: usize,
}

impl<'a> Body<'a> {
    pub fn new(
        scope: &'a mut Scope,
        kind: &'a str,
        signature: &'a Signature,
        signatures: &'a Signatures,
    ) -> Self {
        let mut body = Body {
            scope,
            kind,
            outputs: &signature.outputs,
            signatures,
            shapes: HashMap::new(),
            sites: HashMap::new(),
            every_site: Vec::new(),
            placed: Vec::new(),
            hidden: HashSet::new(),
            blocks: 0,
        };
        for p in &signature.params {
            // An input's fields are read first in the graph's block, the first one met
            body.bind(&p.key, Found::from(p.shape.clone()), 0, None, p.at);
        }
        body
    }

    // Statements

    /// The graph's own block, lowered, with the Separate Bundles of what its names hold.
    pub fn graph(mut self, body: Vec<Stmt>) -> Vec<Stmt> {
        let id = self.new_block();
        let body = self.block(body, id, &Bindings::new());
        let mut next = 0;
        self.place(body, &mut next)
    }

    fn new_block(&mut self) -> usize {
        self.blocks += 1;
        self.blocks - 1
    }

    fn block(&mut self, body: Vec<Stmt>, id: usize, bindings: &Bindings) -> Vec<Stmt> {
        body.into_iter()
            .enumerate()
            .map(|(i, stmt)| self.statement(stmt, id, i, bindings))
            .collect()
    }

    fn statement(&mut self, stmt: Stmt, block: usize, at: usize, bindings: &Bindings) -> Stmt {
        match stmt {
            Stmt::Frame(mut f) => {
                let id = self.new_block();
                f.body = self.block(f.body, id, bindings);
                Stmt::Frame(f)
            }
            Stmt::Assign(mut a) => {
                let (value, found) = match a.value {
                    AssignValue::BodyCall(c) => {
                        let (c, found) = self.zone(c);
                        (AssignValue::BodyCall(c), found)
                    }
                    AssignValue::NamelessGraph(g) => {
                        (AssignValue::NamelessGraph(self.nameless(g)), Found::Plain)
                    }
                    AssignValue::Expr(e) => {
                        let (e, found) = self.value(e, bindings);
                        (AssignValue::Expr(e), found)
                    }
                };
                a.value = value;
                self.bind(&a.name, found, block, Some(at), At::new(a.line, a.col));
                Stmt::Assign(a)
            }
            Stmt::Return(mut r) => {
                let outputs = self.outputs;
                r.value = self.returned(r.value, bindings, outputs);
                Stmt::Return(r)
            }
        }
    }

    /// A return's value, held to the shapes of the outputs it gives.
    fn returned(
        &mut self,
        value: ReturnValue,
        bindings: &Bindings,
        outputs: &[Port],
    ) -> ReturnValue {
        match value {
            ReturnValue::Record(mut r) => {
                for f in &mut r.fields {
                    let (v, found) = self.value(f.value.clone(), bindings);
                    f.value = v;
                    let name = key(f.name.as_deref().unwrap_or_default());
                    let out = outputs.iter().find(|o| key(&o.name) == name);
                    self.expect(out.and_then(|o| o.shape.as_ref()), &found, At::of(&f.value));
                }
                ReturnValue::Record(r)
            }
            ReturnValue::Expr(e) => {
                let (v, found) = self.value(e, bindings);
                if let [only] = outputs {
                    self.expect(only.shape.as_ref(), &found, At::of(&v));
                }
                ReturnValue::Expr(v)
            }
        }
    }

    fn expect(&mut self, wanted: Option<&Shape>, found: &Found, at: At) {
        if let (Some(wanted), Some(found)) = (wanted, found.shape()) {
            if found != wanted {
                let message = format!("expects {}, receives {}", wanted.name(), found.name());
                self.scope.error(at.line, at.col, message);
            }
        }
    }

    /// `name` holds a value of `found`; one that has fields is read through a Separate Bundle
    /// placed after statement `after` of `block` (first in the block when none).
    fn bind(&mut self, name: &str, found: Found, block: usize, after: Option<usize>, at: At) {
        if let Some(shape) = found.shape().filter(|s| s.has_fields()) {
            self.every_site.push(Site {
                block,
                after,
                name: name.to_owned(),
                at,
                shape: shape.clone(),
                hidden: None,
            });
            self.sites
                .insert(name.to_owned(), self.every_site.len() - 1);
        } else {
            self.sites.remove(name);
        }
        self.shapes.insert(name.to_owned(), found);
    }

    /// The Separate Bundle of the fields of what `name` holds, named on its first read.
    fn separation(&mut self, name: &str, at: At) -> Expr {
        let i = self.sites[name];
        if self.every_site[i].hidden.is_none() {
            let mut hidden = format!("{name} fields");
            let mut n = 1;
            while self.hidden.contains(&hidden) {
                n += 1;
                hidden = format!("{name} fields {n}");
            }
            self.hidden.insert(hidden.clone());
            self.every_site[i].hidden = Some(hidden);
            self.placed.push(i);
        }
        at.reference(self.every_site[i].hidden.as_deref().unwrap_or_default())
    }

    /// The blocks of `body`, numbered as `block` met them, each with a Separate Bundle for each
    /// name it binds whose fields are read: right after the statement that binds it, first in
    /// the block for an input or a state, in the order they are first read.
    fn place(&mut self, body: Vec<Stmt>, next: &mut usize) -> Vec<Stmt> {
        let id = *next;
        *next += 1;
        let body: Vec<Stmt> = body
            .into_iter()
            .map(|stmt| self.place_inner(stmt, next))
            .collect();
        let sites: Vec<Site> = self
            .placed
            .iter()
            .map(|&i| self.every_site[i].clone())
            .filter(|s| s.block == id)
            .collect();
        let mut out: Vec<Stmt> = Vec::with_capacity(body.len() + sites.len());
        let after = |i: Option<usize>, out: &mut Vec<Stmt>, me: &mut Self| {
            for s in sites.iter().filter(|s| s.after == i) {
                out.push(me.separate(s));
            }
        };
        after(None, &mut out, self);
        for (i, stmt) in body.into_iter().enumerate() {
            out.push(stmt);
            after(Some(i), &mut out, self);
        }
        out
    }

    fn place_inner(&mut self, stmt: Stmt, next: &mut usize) -> Stmt {
        match stmt {
            Stmt::Frame(mut f) => {
                f.body = self.place(f.body, next);
                Stmt::Frame(f)
            }
            Stmt::Assign(mut a) => {
                if let Some(body) = a.value.body_mut() {
                    *body = self.place(std::mem::take(body), next);
                }
                Stmt::Assign(a)
            }
            Stmt::Return(r) => Stmt::Return(r),
        }
    }

    /// `name fields = SeparateBundle(name) -> (…)`, its outputs named by the fields.
    fn separate(&mut self, site: &Site) -> Stmt {
        let at = site.at;
        let outputs = self.field_params(&site.shape, at);
        let call = at.call(
            "SeparateBundle",
            vec![at.arg(None, at.reference(&site.name), None)],
            None,
            Some(outputs),
        );
        Stmt::Assign(Assign {
            name: site.hidden.clone().unwrap_or_default(),
            value: AssignValue::Expr(call),
            line: at.line,
            col: at.col,
            look: None,
            annotations: Vec::new(),
        })
    }

    fn field_params(&mut self, shape: &Shape, at: At) -> Vec<Param> {
        if shape.kind == Kind::Variant {
            return vec![at.param(CASE, "Int")];
        }
        shape
            .fields()
            .iter()
            .map(|f| at.param(&f.name, &self.scope.blender_type(f)))
            .collect()
    }

    /// The scope around a block of its own: what it binds is gone once it ends.
    fn scoped<T>(&mut self, inner: impl FnOnce(&mut Self) -> T) -> T {
        let saved = (self.shapes.clone(), self.sites.clone());
        let out = inner(self);
        (self.shapes, self.sites) = saved;
        out
    }

    // Zones and graphs with no name

    /// A call with a body: its items take their types lowered, its body the states' shapes.
    fn zone(&mut self, mut c: BodyCall) -> (BodyCall, Found) {
        let block = self.new_block();
        let mut inner: Vec<(String, Found)> = Vec::new();
        for a in &mut c.args {
            let found = self.state(a);
            if let Some(name) = &a.name {
                let k = a.alias.clone().unwrap_or_else(|| key(name));
                match inner.iter_mut().find(|(n, _)| *n == k) {
                    Some(slot) => slot.1 = found,
                    None => inner.push((k, found)),
                }
            }
        }
        let at = At::new(c.line, c.col);
        let states: Vec<Port> = inner
            .iter()
            .map(|(k, found)| Port {
                key: k.clone(),
                name: k.clone(),
                at,
                shape: found.shape().cloned(),
                built_default: None,
            })
            .collect();
        c.body = self.scoped(|me| {
            for (k, found) in &inner {
                me.bind(k, found.clone(), block, None, at);
            }
            me.inner_block(std::mem::take(&mut c.body), block, &states)
        });
        let found = if inner.is_empty() {
            Found::Plain
        } else {
            Found::outputs(inner.into_iter().map(|(k, f)| (k, f.shape().cloned())))
        };
        (c, found)
    }

    /// An item of a zone: its type lowered, its value held to it.
    fn state(&mut self, a: &mut Arg) -> Found {
        let Some(t) = &mut a.type_decl else {
            let (v, found) = self.value(a.value.clone(), &Bindings::new());
            a.value = v;
            return found;
        };
        let shape = self.scope.shape(&t.type_name, &t.options);
        if let Some(s) = &shape {
            t.type_name = s.blender_type().to_owned();
        }
        if !is_no_value(&a.value) {
            let (v, found) = self.value(a.value.clone(), &Bindings::new());
            a.value = v;
            self.expect(shape.as_ref(), &found, At::of(&a.value));
        }
        Found::from(shape)
    }

    /// The statements of a zone or of a graph with no name: its returns held to `outputs`.
    fn inner_block(&mut self, body: Vec<Stmt>, block: usize, outputs: &[Port]) -> Vec<Stmt> {
        let none = Bindings::new();
        body.into_iter()
            .enumerate()
            .map(|(i, stmt)| match stmt {
                Stmt::Return(mut r) => {
                    r.value = self.returned(r.value, &none, outputs);
                    Stmt::Return(r)
                }
                stmt => self.statement(stmt, block, i, &none),
            })
            .collect()
    }

    fn nameless(&mut self, mut g: NamelessGraph) -> NamelessGraph {
        let block = self.new_block();
        let lowered = interface(
            self.scope,
            self.kind,
            &g.params,
            &g.outputs,
            g.single_output,
        );
        g.params = lowered.params;
        g.outputs = lowered.outputs;
        let signature = lowered.signature;
        g.body = self.scoped(|me| {
            for p in &signature.params {
                me.bind(&p.key, Found::from(p.shape.clone()), block, None, p.at);
            }
            me.inner_block(std::mem::take(&mut g.body), block, &signature.outputs)
        });
        g
    }

    // Expressions

    /// The expression lowered, and the Shape of its value.
    pub fn value(&mut self, e: Expr, bindings: &Bindings) -> (Expr, Found) {
        match e {
            Expr::Ref(r) => {
                if let Some((bound, found)) = bindings.get(&r.name) {
                    return (bound.clone(), found.clone());
                }
                let found = self.shapes.get(&r.name).cloned().unwrap_or_default();
                (Expr::Ref(r), found)
            }
            Expr::Member(m) => self.member(m, bindings),
            Expr::Call(c) => self.call(c, bindings, None),
            Expr::Pipe(p) => self.pipe(p, bindings),
            Expr::With(w) => self.with(w, bindings),
            Expr::Match(m) => self.choose(m, bindings),
            Expr::Cond(c) => self.cond(c, bindings),
            Expr::BinOp(mut b) => {
                *b.left = self.value(*b.left, bindings).0;
                *b.right = self.value(*b.right, bindings).0;
                (Expr::BinOp(b), Found::Plain)
            }
            Expr::Neg(mut n) => {
                *n.value = self.value(*n.value, bindings).0;
                (Expr::Neg(n), Found::Plain)
            }
            Expr::Not(mut n) => {
                *n.value = self.value(*n.value, bindings).0;
                (Expr::Not(n), Found::Plain)
            }
            Expr::Tuple(mut t) => {
                t.items = t
                    .items
                    .into_iter()
                    .map(|x| self.value(x, bindings).0)
                    .collect();
                (Expr::Tuple(t), Found::Plain)
            }
            e @ (Expr::Number(_) | Expr::String(_) | Expr::Bool(_)) => (e, Found::Plain),
        }
    }

    fn pipe(&mut self, mut p: Pipe, bindings: &Bindings) -> (Expr, Found) {
        let (left, piped) = self.value(*p.left, bindings);
        *p.left = left;
        match *p.call {
            Expr::Member(mut m) => {
                let (target, found) = self.called(*m.target, bindings, &piped);
                *m.target = target;
                let out = Found::from(found.output(&key(&m.socket)));
                *p.call = Expr::Member(m);
                (Expr::Pipe(p), out)
            }
            call => {
                let (call, found) = self.called(call, bindings, &piped);
                *p.call = call;
                (Expr::Pipe(p), found)
            }
        }
    }

    /// What a pipe gives its value to: a call, the value piped first; else any expression.
    fn called(&mut self, e: Expr, bindings: &Bindings, piped: &Found) -> (Expr, Found) {
        match e {
            Expr::Call(c) => self.call(c, bindings, Some(piped)),
            e => self.value(e, bindings),
        }
    }

    fn cond(&mut self, mut c: Cond, bindings: &Bindings) -> (Expr, Found) {
        *c.cond = self.value(*c.cond, bindings).0;
        let (then, a) = self.value(*c.then, bindings);
        let (orelse, b) = self.value(*c.orelse, bindings);
        (*c.then, *c.orelse) = (then, orelse);
        if let (Some(x), Some(y)) = (a.shape(), b.shape()) {
            if x != y {
                let message = format!(
                    "the two values of '?' are a {} and a {}",
                    x.name(),
                    y.name()
                );
                self.scope.error(c.line, c.col, message);
            }
        }
        let found = if matches!(a, Found::Plain) { b } else { a };
        (Expr::Cond(c), found)
    }

    fn member(&mut self, mut m: Member, bindings: &Bindings) -> (Expr, Found) {
        let at = At::new(m.line, m.col);
        let free = match &*m.target {
            Expr::Ref(r) if !bindings.contains_key(&r.name) => Some(r.name.clone()),
            _ => None,
        };
        if let Some(name) = free.as_deref().filter(|n| !self.shapes.contains_key(*n)) {
            match self.type_member(m, name, at, bindings) {
                Ok(read) => return read,
                Err(back) => m = back,
            }
        }
        let (target, found) = self.value(*m.target, bindings);
        *m.target = target;
        if let Found::Outputs(_) = found {
            let out = found.output(&key(&m.socket));
            return (Expr::Member(m), Found::from(out));
        }
        let Some(shape) = found.shape().cloned() else {
            return (Expr::Member(m), Found::Plain);
        };
        self.field_of(m, free, &shape, at)
    }

    /// `Name.case` where `Name` is a type of the scope: the case of an enum, an error for a
    /// record. The member back when `name` is no type.
    fn type_member(
        &mut self,
        m: Member,
        name: &str,
        at: At,
        bindings: &Bindings,
    ) -> Result<(Expr, Found), Member> {
        let Some(decl) = self.scope.find(name).cloned() else {
            return Err(m);
        };
        if let TypeDecl::Enum(_) = &*decl {
            let socket = m.socket.clone();
            return Ok(self.case(&decl, &socket, Expr::Member(m), bindings));
        }
        let message = format!(
            "{0} is a record: build one with {0}(…), read a field of a value",
            decl.name()
        );
        self.scope.error(at.line, at.col, message);
        Ok((Expr::Member(m), Found::Plain))
    }

    /// `value.field` where `value` has `shape`: the column of a table, the field of a record
    /// bundle. `free` is the name of the value when it is a name no binding holds.
    fn field_of(
        &mut self,
        m: Member,
        free: Option<String>,
        shape: &Shape,
        at: At,
    ) -> (Expr, Found) {
        match shape.kind {
            Kind::Enum => return (Expr::Member(m), Found::Plain),
            Kind::Variant => {
                let message = format!(
                    "{} is an enum: read the fields of its cases in a match",
                    shape.name()
                );
                self.scope.error(at.line, at.col, message);
                return (Expr::Member(m), Found::Plain);
            }
            Kind::Record | Kind::Table => {}
        }
        let Some(f) = self.field(shape, &m.socket, at) else {
            return (Expr::Member(m), Found::Plain);
        };
        let found = Found::from(self.scope.shape_of(&f));
        if shape.kind == Kind::Table {
            let Some(read) = self.column(shape, &f, &found, at, |at, setting| {
                at.call(
                    "NamedAttribute",
                    vec![at.arg(Some("name"), at.string(&f.name), None)],
                    Some(setting),
                    None,
                )
            }) else {
                return (Expr::Member(m), Found::Plain);
            };
            return (at.member(read, "attribute"), found);
        }
        if let Some(name) = free.filter(|n| self.sites.contains_key(n)) {
            let fields = self.separation(&name, at);
            return (at.member(fields, &f.name), found);
        }
        let outputs = vec![at.param(&f.name, &self.scope.blender_type(&f))];
        let sep = at.call(
            "SeparateBundle",
            vec![at.arg(None, *m.target, None)],
            None,
            Some(outputs),
        );
        (at.member(sep, &f.name), found)
    }

    /// The node `build` makes of column `f` of a table, by its attribute type; none, after an
    /// error, for a column no attribute holds.
    fn column(
        &mut self,
        table: &Shape,
        f: &Param,
        found: &Found,
        at: At,
        build: impl FnOnce(At, &str) -> Expr,
    ) -> Option<Expr> {
        let is_enum = found.shape().is_some_and(|s| s.kind == Kind::Enum);
        let Some(setting) = attribute_type(&f.type_name).or(is_enum.then_some("INT")) else {
            let message = format!(
                "{}.{}: a table's column is a number, a vector, a color, a rotation or a matrix",
                table.decl.name(),
                f.name
            );
            self.scope.error(at.line, at.col, message);
            return None;
        };
        Some(build(at, setting))
    }

    fn field(&mut self, shape: &Shape, name: &str, at: At) -> Option<Param> {
        let fields = shape.fields();
        let found = fields.iter().find(|f| key(&f.name) == key(name)).cloned();
        if found.is_none() {
            let message = format!(
                "{} has no field '{name}'; fields: {}",
                shape.decl.name(),
                field_names(fields)
            );
            self.scope.error(at.line, at.col, message);
        }
        found
    }

    /// `Mode.Walk`, `Command::Spawn(at: p)`: a case's index, or the Bundle of a case with fields.
    /// `e` is what writes it, given back as written after an error.
    fn case(
        &mut self,
        decl: &Rc<TypeDecl>,
        name: &str,
        e: Expr,
        bindings: &Bindings,
    ) -> (Expr, Found) {
        let TypeDecl::Enum(enum_type) = &**decl else {
            return (e, Found::Plain);
        };
        let at = At::of(&e);
        let Some(i) = enum_type.cases.iter().position(|c| c.name == name) else {
            let message = format!(
                "{} has no case '{name}'; cases: {}",
                enum_type.name,
                case_names(enum_type)
            );
            self.scope.error(at.line, at.col, message);
            return (e, Found::Plain);
        };
        let shape = Shape::of(decl);
        let args = match &e {
            Expr::Call(c) => c.args.clone(),
            _ => Vec::new(),
        };
        if shape.kind == Kind::Enum {
            if !args.is_empty() {
                let message = format!("{}.{name} has no fields", enum_type.name);
                self.scope.error(at.line, at.col, message);
            }
            return (at.number(i), Found::Shape(shape));
        }
        self.scope.bundle(&shape, at.line, at.col);
        let case: &EnumCase = &enum_type.cases[i];
        if case.fields.is_none() && !args.is_empty() {
            let message = format!("{}::{name} has no fields", enum_type.name);
            self.scope.error(at.line, at.col, message);
            return (e, Found::Plain);
        }
        let owner = format!("{}::{name}", enum_type.name);
        let mut items = vec![at.arg(Some(CASE), at.number(i), Some(at.param(CASE, "Int")))];
        items.extend(self.items(
            case.fields.as_deref().unwrap_or(&[]),
            args,
            at,
            &owner,
            bindings,
        ));
        (
            at.call("CombineBundle", items, None, None),
            Found::Shape(shape),
        )
    }

    /// The items of a Combine Bundle of a record or a case: every field, in order, typed.
    fn items(
        &mut self,
        params: &[Param],
        args: Vec<Arg>,
        at: At,
        owner: &str,
        bindings: &Bindings,
    ) -> Vec<Arg> {
        let given = self.given(params, args, owner);
        let mut out = Vec::with_capacity(params.len());
        for p in params {
            let a = given
                .iter()
                .find(|(k, _)| *k == key(&p.name))
                .map(|(_, a)| a);
            let wanted = self.scope.shape_of(p);
            let place = a.map_or(at, |a| At::new(a.line, a.col));
            let t = place.param(&p.name, &self.scope.blender_type(p));
            let v = if let Some(a) = a {
                let (v, found) = self.value(a.value.clone(), bindings);
                self.expect(wanted.as_ref(), &found, At::of(&a.value));
                v
            } else if let Some(default) = &p.default {
                self.default(default, wanted.as_ref())
            } else {
                at.reference("_") // the type's zero, as an input with no default
            };
            out.push(place.arg(Some(&p.name), v, Some(t)));
        }
        out
    }

    /// The arguments of a record or a case by the key of their field, each once, the last given
    /// winning.
    fn given(&mut self, params: &[Param], args: Vec<Arg>, owner: &str) -> Vec<(String, Arg)> {
        let mut given: Vec<(String, Arg)> = Vec::new();
        for (n, a) in args.into_iter().enumerate() {
            let k = match &a.name {
                Some(name) => key(name),
                None if n < params.len() => key(&params[n].name),
                None => {
                    let message = format!("{owner} has {} field(s)", params.len());
                    self.scope.error(a.line, a.col, message);
                    continue;
                }
            };
            match given.iter_mut().find(|(g, _)| *g == k) {
                Some(slot) => {
                    let message = format!("field '{k}' given twice");
                    self.scope.error(a.line, a.col, message);
                    slot.1 = a;
                }
                None => given.push((k, a)),
            }
        }
        for (k, a) in &given {
            if !params.iter().any(|p| key(&p.name) == *k) {
                let message = format!(
                    "{owner} has no field '{k}'; fields: {}",
                    field_names(params)
                );
                self.scope.error(a.line, a.col, message);
            }
        }
        given
    }

    fn default(&mut self, default: &Expr, wanted: Option<&Shape>) -> Expr {
        match wanted.and_then(|w| w.enum_decl().filter(|_| w.kind == Kind::Enum)) {
            Some(decl) => {
                let i = self.scope.case_index(decl, default);
                At::of(default).number(i.unwrap_or(0))
            }
            None => self.value(default.clone(), &Bindings::new()).0,
        }
    }

    /// A call that builds a value rather than calls a graph: a record (`Name(…)`, no settings or
    /// outputs written) or a case of an enum (`Enum::case`); none when it is neither.
    fn construction(
        &mut self,
        c: &Call,
        at: At,
        unwritten: bool,
        bindings: &Bindings,
    ) -> Option<(Expr, Found)> {
        if let Some(decl) = self.scope.find_record(&c.name).filter(|_| unwritten) {
            let shape = Shape::of(&decl);
            self.scope.bundle(&shape, at.line, at.col);
            let items = self.items(shape.fields(), c.args.clone(), at, decl.name(), bindings);
            return Some((
                at.call("CombineBundle", items, None, None),
                Found::Shape(shape),
            ));
        }
        if let Some((owner, case)) = c.name.rsplit_once("::") {
            if let Some(decl) = self.scope.find_enum(owner) {
                let case = case.to_owned();
                return Some(self.case(&decl, &case, Expr::Call(c.clone()), bindings));
            }
        }
        None
    }

    fn call(&mut self, mut c: Call, bindings: &Bindings, piped: Option<&Found>) -> (Expr, Found) {
        let at = At::new(c.line, c.col);
        let unwritten = c.settings.is_empty() && c.outputs.is_none();
        let own = self.signatures.contains_key(&c.name);
        if piped.is_none() && !own {
            if let Some(built) = self.construction(&c, at, unwritten, bindings) {
                return built;
            }
        }
        let callee = self
            .signatures
            .get(&c.name)
            .or_else(|| self.signatures.get(&key(&c.name)))
            .cloned();
        let mut found = Vec::with_capacity(c.args.len());
        for a in &mut c.args {
            let (v, shape) = self.value(a.value.clone(), bindings);
            a.value = v;
            if let Some(t) = &mut a.type_decl {
                if let Some(s) = self.scope.shape_of(t) {
                    t.type_name = s.blender_type().to_owned();
                }
            }
            found.push(shape);
        }
        let declared = c.outputs.take().map(|outs| {
            outs.into_iter()
                .map(|p| self.declared(p))
                .collect::<Vec<_>>()
        });
        let Some(callee) = callee else {
            let Some(declared) = declared else {
                return (Expr::Call(c), Found::Plain);
            };
            let shapes: Vec<(String, Option<Shape>)> =
                declared.iter().map(|(p, s)| (p.key(), s.clone())).collect();
            c.outputs = Some(declared.into_iter().map(|(p, _)| p).collect());
            let found = if c.single_output {
                Found::from(shapes.into_iter().next().and_then(|(_, s)| s))
            } else {
                Found::outputs(shapes)
            };
            return (Expr::Call(c), found);
        };
        c.outputs = declared.map(|d| d.into_iter().map(|(p, _)| p).collect());
        self.call_inputs(&mut c, &callee, &found, piped);
        (Expr::Call(c), callee.found())
    }

    /// An output a call declares (`SeparateBundle(b) -> (p: Player)`), its type lowered.
    fn declared(&mut self, p: Param) -> (Param, Option<Shape>) {
        let Some(shape) = self.scope.shape_of(&p) else {
            return (p, None);
        };
        let q = Param {
            type_name: shape.blender_type().to_owned(),
            default: None,
            options: p
                .options
                .iter()
                .filter(|o| {
                    !(shape.kind == Kind::Table
                        && o.name.as_deref() == Some(super::scope::TABLE_OPTION))
                })
                .cloned()
                .collect(),
            ..p
        };
        (q, Some(shape))
    }

    /// A graph's call: what it gives held to the inputs' shapes, the record inputs it leaves
    /// out built.
    fn call_inputs(
        &mut self,
        c: &mut Call,
        callee: &Signature,
        found: &[Found],
        piped: Option<&Found>,
    ) {
        let at = At::new(c.line, c.col);
        let params = &callee.params;
        let mut given = HashSet::new();
        let mut n = 0;
        if let Some(piped) = piped {
            n = 1;
            if let Some(first) = params.first() {
                self.expect(first.shape.as_ref(), piped, at);
                given.insert(first.key.clone());
            }
        }
        for (a, shape) in c.args.iter().zip(found) {
            let p = match &a.name {
                None => {
                    n += 1;
                    params.get(n - 1)
                }
                Some(name) => {
                    let k = key(name);
                    params.iter().find(|p| p.key == k || key(&p.name) == k)
                }
            };
            if let Some(p) = p {
                self.expect(p.shape.as_ref(), shape, At::of(&a.value));
                given.insert(p.key.clone());
            }
        }
        for p in params {
            if let (Some(built), false) = (&p.built_default, given.contains(&p.key)) {
                let value = relocated(built.clone(), at);
                c.args.push(at.arg(Some(&p.key), value, None));
            }
        }
    }

    fn with(&mut self, w: With, bindings: &Bindings) -> (Expr, Found) {
        let at = At::new(w.line, w.col);
        let written = (*w.target).clone();
        let (target, found) = self.value(*w.target, bindings);
        let Some(shape) = found
            .shape()
            .filter(|s| matches!(s.kind, Kind::Record | Kind::Table))
            .cloned()
        else {
            let message = format!(
                "with changes the fields of a record or the columns of a table: {} is neither",
                what(&written, &found)
            );
            self.scope.error(at.line, at.col, message);
            return (target, found);
        };
        let mut out = target;
        for a in w.fields {
            let place = At::new(a.line, a.col);
            let Some(f) = self.field(&shape, a.name.as_deref().unwrap_or_default(), place) else {
                continue;
            };
            let written = At::of(&a.value);
            let (v, found) = self.value(a.value, bindings);
            let wanted = Found::from(self.scope.shape_of(&f));
            self.expect(wanted.shape(), &found, written);
            let Some(stored) = self.store_field(&shape, &f, &wanted, place, out.clone(), v) else {
                continue;
            };
            out = stored;
        }
        (out, Found::Shape(shape))
    }

    /// `target` with field `f` written as `v`: a named attribute of a table (on points, its
    /// default domain), an item of a record's bundle; none, after an error, for a column no
    /// attribute holds.
    fn store_field(
        &mut self,
        shape: &Shape,
        f: &Param,
        wanted: &Found,
        place: At,
        target: Expr,
        v: Expr,
    ) -> Option<Expr> {
        if shape.kind == Kind::Table {
            return self.column(shape, f, wanted, place, |at, setting| {
                at.call(
                    "StoreNamedAttribute",
                    vec![
                        at.arg(Some("geometry"), target, None),
                        at.arg(Some("name"), at.string(&f.name), None),
                        at.arg(Some("value"), v, None),
                    ],
                    Some(setting),
                    None,
                )
            });
        }
        let blender = self.scope.blender_type(f);
        let item = item_type(&blender).map_or_else(|| blender.to_uppercase(), str::to_owned);
        Some(place.call(
            "StoreBundleItem",
            vec![
                place.arg(Some("bundle"), target, None),
                place.arg(Some("path"), place.string(&f.name), None),
                place.arg(Some("item"), v, None),
            ],
            Some(&item),
            None,
        ))
    }

    /// `match`: an Index Switch on the case's index, in the order of the cases.
    fn choose(&mut self, m: Match, bindings: &Bindings) -> (Expr, Found) {
        let at = At::new(m.line, m.col);
        let written = (*m.subject).clone();
        let (subject, found) = self.value((*m.subject).clone(), bindings);
        let Some((shape, decl)) = found
            .shape()
            .filter(|s| matches!(s.kind, Kind::Enum | Kind::Variant))
            .and_then(|s| Some((s.clone(), s.enum_decl()?.clone())))
        else {
            let message = format!(
                "match chooses by the case of an enum: {} is not one",
                what(&written, &found)
            );
            self.scope.error(at.line, at.col, message);
            return (Expr::Match(m), Found::Plain);
        };
        let Some((cases, other)) = self.cases(&m, &decl) else {
            return (Expr::Match(m), Found::Plain);
        };
        let index = if shape.kind == Kind::Enum {
            subject.clone()
        } else {
            self.case_of(&written, &subject, bindings)
        };
        let mut values = vec![at.arg(None, index, None)];
        let mut found = Found::Plain;
        for d in &decl.cases {
            let c = cases.iter().find(|c| c.name == d.name).or(other.as_ref());
            let Some(c) = c else { continue };
            let bound = if c.name == "_" {
                bindings.clone()
            } else {
                self.bound(c, d, &subject, bindings)
            };
            let (v, s) = self.value(c.value.clone(), &bound);
            let place = At::new(c.line, c.col);
            if let (Some(a), Some(b)) = (found.shape(), s.shape()) {
                if a != b {
                    let message = format!(
                        "the cases of a match give a {} and a {}",
                        a.name(),
                        b.name()
                    );
                    self.scope.error(place.line, place.col, message);
                }
            }
            if matches!(found, Found::Plain) {
                found = s;
            }
            values.push(place.arg(None, v, None));
        }
        (at.call("IndexSwitch", values, None, None), found)
    }

    /// The cases a match handles by name, each once and of the enum, and its `_`; none when
    /// some case of the enum is handled by neither.
    fn cases(
        &mut self,
        m: &Match,
        decl: &base_node::ast::EnumType,
    ) -> Option<(Vec<MatchCase>, Option<MatchCase>)> {
        let mut cases: Vec<MatchCase> = Vec::new();
        let mut other = None;
        for c in &m.cases {
            if c.name == "_" {
                if other.is_some() {
                    self.scope
                        .error(c.line, c.col, "'_' written twice in a match".to_owned());
                }
                other = Some(c.clone());
            } else if cases.iter().any(|d| d.name == c.name) {
                self.scope
                    .error(c.line, c.col, format!("case '{}' handled twice", c.name));
            } else if decl.cases.iter().all(|d| d.name != c.name) {
                let message = format!(
                    "{} has no case '{}'; cases: {}",
                    decl.name,
                    c.name,
                    case_names(decl)
                );
                self.scope.error(c.line, c.col, message);
            } else {
                cases.push(c.clone());
            }
        }
        let missing: Vec<&str> = decl
            .cases
            .iter()
            .filter(|d| cases.iter().all(|c| c.name != d.name))
            .map(|d| d.name.as_str())
            .collect();
        if !missing.is_empty() && other.is_none() {
            let message = format!(
                "match does not handle {} of {}: handle them or write _",
                missing.join(", "),
                decl.name
            );
            self.scope.error(m.line, m.col, message);
            return None;
        }
        Some((cases, other))
    }

    /// The index of the case of an enum with fields: its Bundle's item `case`.
    fn case_of(&mut self, written: &Expr, subject: &Expr, bindings: &Bindings) -> Expr {
        let at = At::of(written);
        let name = match written {
            Expr::Ref(r) if !bindings.contains_key(&r.name) => Some(r.name.as_str()),
            _ => None,
        };
        if let Some(name) = name.filter(|n| self.sites.contains_key(*n)) {
            let fields = self.separation(name, at);
            return at.member(fields, CASE);
        }
        let sep = at.call(
            "SeparateBundle",
            vec![at.arg(None, subject.clone(), None)],
            None,
            Some(vec![at.param(CASE, "Int")]),
        );
        at.member(sep, CASE)
    }

    /// The names a case binds, each the read of its field from the subject's Bundle.
    fn bound(
        &mut self,
        c: &MatchCase,
        d: &EnumCase,
        subject: &Expr,
        bindings: &Bindings,
    ) -> Bindings {
        let Some(names) = &c.bindings else {
            return bindings.clone();
        };
        let at = At::new(c.line, c.col);
        let Some(fields) = &d.fields else {
            self.scope
                .error(at.line, at.col, format!("case '{}' has no fields", c.name));
            return bindings.clone();
        };
        let mut out = bindings.clone();
        for b in names {
            let Some(f) = fields.iter().find(|f| key(&f.name) == key(b)) else {
                let message = format!(
                    "case '{}' has no field '{b}'; fields: {}",
                    c.name,
                    field_names(fields)
                );
                self.scope.error(at.line, at.col, message);
                continue;
            };
            let outputs = vec![at.param(&f.name, &self.scope.blender_type(f))];
            let sep = at.call(
                "SeparateBundle",
                vec![at.arg(None, subject.clone(), None)],
                None,
                Some(outputs),
            );
            let found = Found::from(self.scope.shape_of(f));
            out.insert(b.clone(), (at.member(sep, &f.name), found));
        }
        out
    }
}

/// What a value is, for an error: `'p', a Player,`, `'x'`, `this value`.
fn what(e: &Expr, found: &Found) -> String {
    let name = match e {
        Expr::Ref(r) => format!("'{}'", r.name),
        _ => "this value".to_owned(),
    };
    match found.shape() {
        Some(s) => format!("{name}, a {},", s.name()),
        None => name,
    }
}
