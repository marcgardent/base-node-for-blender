//! A `.bn` or `.pybn` text as highlighted HTML, a `<span class="line">` per
//! line, from base-node's tokens (comments kept): keywords, node calls,
//! types, numbers and colors, strings, comments. A text that does not
//! tokenize is shown plain.

use base_node::TokenKind;

use crate::svg::esc;
use crate::syntax::Syntax;

pub fn highlight(source: &str, syntax: Syntax) -> String {
    let lines: Vec<Vec<char>> = source.lines().map(|l| l.chars().collect()).collect();
    let mut classes: Vec<Vec<Option<&'static str>>> =
        lines.iter().map(|l| vec![None; l.len()]).collect();
    if let Ok(tokens) = syntax.tokens(source) {
        let next_code = |i: usize| {
            tokens[i + 1..]
                .iter()
                .find(|t| !matches!(t.kind, TokenKind::Comment))
        };
        let last_code = |i: usize| {
            tokens[..i]
                .iter()
                .rfind(|t| !matches!(t.kind, TokenKind::Comment))
        };
        for (i, t) in tokens.iter().enumerate() {
            let class = match &t.kind {
                TokenKind::Keyword => Some("k"),
                TokenKind::Number | TokenKind::Color => Some("n"),
                TokenKind::String | TokenKind::OpenString => Some("s"),
                TokenKind::Comment => Some("c"),
                TokenKind::Ident => {
                    let next = next_code(i);
                    if next.is_some_and(|n| n.is("(") || n.is("[")) {
                        Some("f")
                    } else if next.is_some_and(|n| n.text == "graph")
                        || last_code(i).is_some_and(|n| n.is("@"))
                    {
                        // A graph's kind: `geometry graph`, `@geometry`
                        Some("k")
                    } else if t.text.chars().next().is_some_and(char::is_uppercase) {
                        Some("t")
                    } else {
                        None
                    }
                }
                TokenKind::Punct(_) => Some("p"),
                TokenKind::Eof => None,
            };
            let Some(class) = class else { continue };
            // As many characters as it takes in the source: a string's quotes and escapes too.
            let (mut line, mut col) = (t.line.saturating_sub(1), t.col.saturating_sub(1));
            for _ in 0..t.width {
                if line >= classes.len() {
                    break;
                }
                if col >= classes[line].len() {
                    line += 1;
                    col = 0;
                    continue;
                }
                classes[line][col] = Some(class);
                col += 1;
            }
        }
    }
    let mut html = String::new();
    for (n, (line, marks)) in lines.iter().zip(&classes).enumerate() {
        html.push_str(&format!(r#"<span class="line" data-line="{}">"#, n + 1));
        let mut i = 0;
        while i < line.len() {
            let class = marks[i];
            let start = i;
            while i < line.len() && marks[i] == class {
                i += 1;
            }
            let text: String = line[start..i].iter().collect();
            match class {
                Some(c) => html.push_str(&format!(r#"<span class="{c}">{}</span>"#, esc(&text))),
                None => html.push_str(&esc(&text)),
            }
        }
        html.push_str("</span>");
    }
    html
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn calls_keywords_and_comments() {
        let html = highlight(
            "// hi\ngeometry graph g() -> Geometry {\n  return MeshCube(size: 1.0)\n}\n",
            Syntax::Bn,
        );
        assert!(html.contains(r#"<span class="c">// hi</span>"#));
        assert!(html.contains(r#"<span class="k">geometry</span>"#));
        assert!(html.contains(r#"<span class="f">MeshCube</span>"#));
        assert!(html.contains(r#"<span class="t">Geometry</span>"#));
        assert!(html.contains(r#"<span class="n">1.0</span>"#));
        assert_eq!(html.matches(r#"class="line""#).count(), 4);
    }

    #[test]
    fn a_string_with_escapes_is_one_string() {
        let html = highlight(r#"x = F(s: "a \"b\" \u{1F600}", t: 1.0)"#, Syntax::Bn);
        assert!(html.contains(r#"<span class="s">&quot;a \&quot;b\&quot; \u{1F600}&quot;</span>"#));
        assert!(html.contains(r#"<span class="n">1.0</span>"#));
        assert!(highlight("x = inf", Syntax::Bn).contains(r#"<span class="n">inf</span>"#));
    }

    #[test]
    fn pybn_too() {
        let html = highlight(
            "# hi\n@geometry\ndef g() -> Geometry:\n    \"\"\"A\nB\"\"\"\n    return MeshCube(size=1.0)\n",
            Syntax::Pybn,
        );
        assert!(html.contains(r#"<span class="c"># hi</span>"#), "{html}");
        assert!(
            html.contains(r#"<span class="k">geometry</span>"#),
            "{html}"
        );
        assert!(html.contains(r#"<span class="k">def</span>"#), "{html}");
        assert!(
            html.contains(r#"<span class="f">MeshCube</span>"#),
            "{html}"
        );
        assert!(
            html.contains(r#"<span class="t">Geometry</span>"#),
            "{html}"
        );
        assert!(html.contains(r#"<span class="n">1.0</span>"#), "{html}");
        // A string over two lines is a string on both
        assert!(
            html.contains(r#"<span class="s">B&quot;&quot;&quot;</span>"#),
            "{html}"
        );
    }

    #[test]
    fn markup_is_escaped() {
        assert!(highlight("x < y", Syntax::Bn).contains("&lt;"));
    }
}
