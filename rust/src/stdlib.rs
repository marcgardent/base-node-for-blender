//! The standard library, built into the crate: what a `use` of a stdlib module finds when a text
//! is checked against a target (`stdlib/` of the repository, as Python's `targets._module` reads
//! it). A module is parsed the first time a text uses it, then kept. A module the stdlib does not
//! have is not found: its calls are not followed.

use base_node::ast::{key, File};
use std::rc::Rc;
use std::sync::OnceLock;

use crate::records::{Lowered, Lowering};

/// (name, text) of each module of `stdlib/`, by name: build.rs lists the `.bn` files there, so
/// adding a module edits nothing here, and a stdlib with no pro module, as here, builds with the
/// free ones alone.
pub const MODULES: &[(&str, &str)] = &include!(concat!(env!("OUT_DIR"), "/stdlib_modules.rs"));

/// (version of Blender, its modules) of each folder `stdlib/<x.y>/`: the modules that version
/// builds from a text of its own, with the interface of the module of `stdlib/` of that name.
pub const VERSIONS: &[(&str, &[(&str, &str)])] =
    &include!(concat!(env!("OUT_DIR"), "/stdlib_versions.rs"));

static PARSED: [OnceLock<Option<File>>; MODULES.len()] = [const { OnceLock::new() }; MODULES.len()];
static PARSED_VERSIONS: OnceLock<Vec<Vec<OnceLock<Option<File>>>>> = OnceLock::new();

/// Module `name` of the stdlib, parsed; none when the stdlib does not have it.
pub fn module(name: &str) -> Option<File> {
    let i = MODULES.iter().position(|(n, _)| *n == name)?;
    PARSED[i]
        .get_or_init(|| {
            base_node::parse(
                MODULES[i].1,
                &format!("{name}.bn"),
                base_node::ReadOptions::default(),
            )
            .ok()
        })
        .clone()
}

/// Module `name` of the stdlib as Blender `version` ("4.5") builds it: its implementation of
/// `stdlib/<x.y>/` when that version has one, else the module of `stdlib/`.
pub fn module_for(version: Option<&str>, name: &str) -> Option<File> {
    let Some(version) = version else {
        return module(name);
    };
    let Some(v) = VERSIONS.iter().position(|(n, _)| *n == version) else {
        return module(name);
    };
    let Some(i) = VERSIONS[v].1.iter().position(|(n, _)| *n == name) else {
        return module(name);
    };
    let parsed = PARSED_VERSIONS.get_or_init(|| {
        VERSIONS
            .iter()
            .map(|(_, ms)| ms.iter().map(|_| OnceLock::new()).collect())
            .collect()
    });
    parsed[v][i]
        .get_or_init(|| {
            base_node::parse(
                VERSIONS[v].1[i].1,
                &format!("{version}/{name}.bn"),
                base_node::ReadOptions::default(),
            )
            .ok()
        })
        .clone()
}

/// `file` lowered as the add-on builds it ([`crate::records`]): each stdlib module it uses brings its
/// records and enums, and its graphs, which a call reads by their shapes and whose record inputs
/// it builds when the call leaves them out. A module the stdlib has not brings nothing.
pub fn lowered(file: &File) -> Lowered {
    let mut lowering = Lowering::new();
    for u in &file.uses {
        let Some(m) = module(&u.name) else {
            continue;
        };
        let m = lowered(&m);
        lowering = lowering.import(m.types().clone());
        let prefixes: Vec<&str> = u
            .alias
            .iter()
            .map(String::as_str)
            .chain([u.name.as_str()])
            .collect();
        for (i, g) in m.file().graphs.iter().enumerate() {
            let Some(signature) = m.signature(i) else {
                continue;
            };
            let k = key(&g.name);
            for prefix in &prefixes {
                for written in [&k, &g.name] {
                    lowering =
                        lowering.callable(&format!("{prefix}::{written}"), Rc::clone(signature));
                }
            }
            if u.names.as_ref().is_none_or(|names| names.contains(&k)) {
                lowering = lowering.callable(&k, Rc::clone(signature));
            }
        }
    }
    lowering.lower(file)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_module_of_the_stdlib_is_built_in_and_parses() {
        let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../stdlib");
        let mut names: Vec<String> = std::fs::read_dir(dir)
            .unwrap()
            .flatten()
            .filter_map(|e| {
                let p = e.path();
                let stem = p.file_stem()?.to_str()?.to_owned();
                p.extension().is_some_and(|x| x == "bn").then_some(stem)
            })
            .collect();
        names.sort();
        let mut built_in: Vec<&str> = MODULES.iter().map(|(n, _)| *n).collect();
        built_in.sort();
        assert_eq!(names, built_in);
        for &(name, text) in MODULES {
            assert!(text.contains(&format!("// @module {name}\n")), "{name}");
            assert!(module(name).is_some(), "{name}");
        }
        assert!(module("nope").is_none());
        for &(version, modules) in VERSIONS {
            for &(name, text) in modules {
                assert!(
                    text.contains(&format!("// @module {name}\n")),
                    "{version}/{name}"
                );
                assert!(
                    MODULES.iter().any(|(n, _)| *n == name),
                    "{version}/{name} has no module of stdlib/"
                );
                assert!(
                    module_for(Some(version), name).is_some(),
                    "{version}/{name}"
                );
            }
        }
        assert_eq!(
            module_for(Some("0.1"), "math").map(|f| f.graphs.len()),
            module("math").map(|f| f.graphs.len())
        );
    }
}
