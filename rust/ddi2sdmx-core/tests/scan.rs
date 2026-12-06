//! The scanner on small documents: what it reads, and what it hands back
//! to lxml. The Python suite (`tests/test_core.py`) checks the same
//! documents against lxml itself.

use ddi2sdmx_core::xml::{scan, ScanError};

const R: &str = "ddi:reusable:3_3";
const L: &str = "ddi:logicalproduct:3_3";

fn namespaces() -> Vec<String> {
    vec![R.to_string(), L.to_string()]
}

/// Local name, line, text of r:ID and outer agencies of one Variable.
type Found = (String, u64, String, Vec<String>);

fn read(xml: &str) -> Result<Vec<Found>, ScanError> {
    let ns = namespaces();
    let mut out = Vec::new();
    scan(
        xml.as_bytes(),
        &ns,
        &["Variable"],
        R,
        u64::MAX,
        |node, outer| {
            let id = node
                .find(R, "ID")
                .and_then(|n| n.text())
                .unwrap_or("")
                .to_string();
            out.push((node.local().to_string(), node.line(), id, outer.to_vec()));
        },
    )?;
    Ok(out)
}

fn wrap(body: &str) -> String {
    format!(r#"<a:Root xmlns:a="ddi:instance:3_3" xmlns:r="{R}" xmlns:l="{L}">{body}</a:Root>"#)
}

fn falls_back(xml: &str) -> bool {
    matches!(read(xml), Err(ScanError::Fallback(_)))
}

#[test]
fn reads_text_references_and_cdata_like_lxml() {
    let xml = wrap("<l:Variable><r:ID>a&amp;b&#x41;<![CDATA[<c>]]></r:ID></l:Variable>");
    let found = read(&xml).unwrap();
    assert_eq!(found[0].2, "a&bA<c>");
}

#[test]
fn text_stops_at_the_first_child_node() {
    // lxml's .text is the text before the first child, comments included.
    let xml = wrap("<l:Variable><r:ID>x<!-- c -->y</r:ID></l:Variable>");
    assert_eq!(read(&xml).unwrap()[0].2, "x");
}

#[test]
fn line_is_where_the_start_tag_ends() {
    let xml = wrap("\n<l:Variable\n  a=\"1\"\n>\n<r:ID>v</r:ID></l:Variable>");
    assert_eq!(read(&xml).unwrap()[0].1, 4);
}

#[test]
fn only_newlines_count_as_line_ends() {
    // libxml2 does not count a lone carriage return.
    let xml = wrap("\r\r\n<l:Variable><r:ID>v</r:ID></l:Variable>");
    assert_eq!(read(&xml).unwrap()[0].1, 2);
}

#[test]
fn agencies_come_from_enclosing_elements_seen_so_far() {
    let xml = wrap(
        "<s agency=\"attr\"><r:Agency> inner </r:Agency>\
         <l:Variable><r:ID>1</r:ID></l:Variable>\
         <l:Variable><r:ID>2</r:ID></l:Variable></s>",
    );
    let found = read(&xml).unwrap();
    assert_eq!(found[0].3, vec!["inner".to_string(), String::new()]);
    assert_eq!(found[1].3, found[0].3);
}

#[test]
fn nested_wanted_elements_are_part_of_the_outer_one() {
    let xml =
        wrap("<l:Variable><r:ID>o</r:ID><l:Variable><r:ID>i</r:ID></l:Variable></l:Variable>");
    let found = read(&xml).unwrap();
    assert_eq!(found.len(), 1);
    assert_eq!(found[0].2, "o");
}

#[test]
fn big_lines_follow_libxml2() {
    // Past line 65535 lxml reports the line of the first child node.
    let pad = "\n".repeat(70_000);
    let xml = wrap(&format!("{pad}<l:Variable>\n\n<r:ID>v</r:ID></l:Variable>"));
    assert_eq!(read(&xml).unwrap()[0].1, 70_003);
    // A comment first has no full line: libxml2 moves on to its sibling.
    let xml = wrap(&format!(
        "{pad}<l:Variable><!--c--><r:ID>v</r:ID></l:Variable>"
    ));
    assert_eq!(read(&xml).unwrap()[0].1, 70_001);
    // ... and when that sibling has no children either, it gives up.
    let xml = wrap(&format!("{pad}<l:Variable><!--c--><r:ID/></l:Variable>"));
    assert_eq!(read(&xml).unwrap()[0].1, 65_535);
    // A childless object past the limit depends on lxml's live tree.
    assert!(falls_back(&wrap(&format!("{pad}<l:Variable/>"))));
}

#[test]
fn object_limit() {
    let xml =
        wrap("<l:Variable><r:ID>1</r:ID></l:Variable><l:Variable><r:ID>2</r:ID></l:Variable>");
    let ns = namespaces();
    let result = scan(xml.as_bytes(), &ns, &["Variable"], R, 1, |_, _| {});
    assert!(matches!(result, Err(ScanError::TooManyObjects)));
}

#[test]
fn hands_back_what_lxml_must_judge() {
    for xml in [
        // Markup lxml rejects, or reads in a way only lxml knows.
        "<!DOCTYPE a><a/>".to_string(),
        "<?xml version=\"1.0\" encoding=\"ISO-8859-1\"?><a/>".to_string(),
        "<?xml version=\"1.1\"?><a/>".to_string(),
        "<a><b></a>".to_string(),
        "<a x=\"1\" x=\"2\"/>".to_string(),
        "<p:a/>".to_string(),
        "<a>&nbsp;</a>".to_string(),
        "<a>&#1;</a>".to_string(),
        "<a>\u{1}</a>".to_string(),
        "<1a/>".to_string(),
        "<a/><b/>".to_string(),
        "text<a/>".to_string(),
        "<a x=\"<\"/>".to_string(),
        "<a><!-- a -- b --></a>".to_string(),
        "<a><!-- a ---></a>".to_string(),
        "<a x=\"1\"y=\"2\"/>".to_string(),
        "<a xmlns:p=\"not a uri\"/>".to_string(),
        "<a xmlns:p=\"\"/>".to_string(),
        "<a xmlns=\"d\u{e9}j\u{e0}:x\"/>".to_string(),
        "<?xml version=\"1.0\"encoding=\"utf-8\"?><a/>".to_string(),
        "<?xml version='1.0' standalone='maybe'?><a/>".to_string(),
        " <?xml version=\"1.0\"?><a/>".to_string(),
        "<a><?xml x?></a>".to_string(),
        "<a><?p:x y?></a>".to_string(),
        "<a>]]></a>".to_string(),
        "".to_string(),
        format!("{}{}", "<a>".repeat(300), "</a>".repeat(300)),
    ] {
        assert!(falls_back(&xml), "should hand back: {xml:.60}");
    }
    assert!(!falls_back(
        "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<a/>\n"
    ));
}
