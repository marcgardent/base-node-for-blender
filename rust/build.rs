//! Lists the modules of `stdlib/` for `src/stdlib.rs`: one `(name, include_str!(…))` per `.bn`,
//! by name, into `$OUT_DIR/stdlib_modules.rs`. Adding a module adds its file and edits no list; a
//! stdlib with no pro module, as here, lists only the free ones. The implementations of one
//! version of Blender (`stdlib/<x.y>/`) go to `$OUT_DIR/stdlib_versions.rs`.
//!
//! The same for the files of `targets/blender/` for `src/targets.rs`, one per `.json`, into
//! `$OUT_DIR/blender_files.rs`: the catalog of each version of Blender and the variants, and a
//! variant of one version (`targets/blender/4.5/gltf.json` as `4.5/gltf`). A new catalog adds its
//! file and edits no list.

use std::env;
use std::fs;
use std::path::{Path, PathBuf};

fn main() {
    list("../stdlib", "bn", "stdlib_modules.rs", false);
    versions("../stdlib", "stdlib_versions.rs");
    list("../targets/blender", "json", "blender_files.rs", true);
}

/// Whether a folder's name is a version of Blender: `4.5`.
fn is_version(name: &str) -> bool {
    let mut parts = name.split('.');
    let number =
        |p: Option<&str>| p.is_some_and(|p| !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit()));
    number(parts.next()) && number(parts.next()) && parts.next().is_none()
}

/// Writes `$OUT_DIR/<dest>`: `[(version, &[(stem, include_str!(path)), …]), …]` of the folders of
/// `dir` named by a version of Blender (`stdlib/4.5/`): the modules that version builds from a text
/// of its own, by version, then by name.
fn versions(dir: &str, dest: &str) {
    let dir = Path::new(&env::var("CARGO_MANIFEST_DIR").unwrap()).join(dir);
    let mut found: Vec<String> = fs::read_dir(&dir)
        .unwrap()
        .flatten()
        .filter(|e| e.path().is_dir())
        .filter_map(|e| e.file_name().to_str().map(str::to_owned))
        .filter(|n| is_version(n))
        .collect();
    found.sort();
    let mut out = String::from("[\n");
    for version in &found {
        let sub = dir.join(version);
        println!("cargo:rerun-if-changed={}", sub.display());
        let mut names: Vec<String> = fs::read_dir(&sub)
            .unwrap()
            .flatten()
            .map(|e| e.path())
            .filter(|p| p.extension().is_some_and(|x| x == "bn"))
            .filter_map(|p| Some(p.file_stem()?.to_str()?.to_owned()))
            .collect();
        names.sort();
        out += &format!("    ({version:?}, &[\n");
        for name in &names {
            let path = sub.join(format!("{name}.bn"));
            println!("cargo:rerun-if-changed={}", path.display());
            out += &format!(
                "        ({name:?}, include_str!({:?})),\n",
                path.display().to_string()
            );
        }
        out += "    ]),\n";
    }
    out += "]\n";
    let dest = PathBuf::from(env::var("OUT_DIR").unwrap()).join(dest);
    fs::write(dest, out).unwrap();
}

/// Writes `$OUT_DIR/<dest>`: `[(stem, include_str!(path)), …]` of the files of `dir` (relative to
/// the crate) with that extension, by name; with `versions`, those of its folders named by a
/// version of Blender too, as `<x.y>/<stem>`.
fn list(dir: &str, extension: &str, dest: &str, versions: bool) {
    let dir = Path::new(&env::var("CARGO_MANIFEST_DIR").unwrap()).join(dir);
    println!("cargo:rerun-if-changed={}", dir.display());
    let stems = |sub: &Path| -> Vec<String> {
        fs::read_dir(sub)
            .unwrap()
            .flatten()
            .map(|e| e.path())
            .filter(|p| p.extension().is_some_and(|x| x == extension))
            .filter_map(|p| Some(p.file_stem()?.to_str()?.to_owned()))
            .collect()
    };
    let mut names = stems(&dir);
    if versions {
        for e in fs::read_dir(&dir).unwrap().flatten() {
            let folder = e.file_name().to_str().unwrap_or_default().to_owned();
            if e.path().is_dir() && is_version(&folder) {
                println!("cargo:rerun-if-changed={}", e.path().display());
                names.extend(
                    stems(&e.path())
                        .into_iter()
                        .map(|n| format!("{folder}/{n}")),
                );
            }
        }
    }
    names.sort();
    let mut out = String::from("[\n");
    for name in &names {
        let path = dir.join(format!("{name}.{extension}"));
        println!("cargo:rerun-if-changed={}", path.display());
        out += &format!(
            "    ({name:?}, include_str!({:?})),\n",
            path.display().to_string()
        );
    }
    out += "]\n";
    let dest = PathBuf::from(env::var("OUT_DIR").unwrap()).join(dest);
    fs::write(dest, out).unwrap();
}
