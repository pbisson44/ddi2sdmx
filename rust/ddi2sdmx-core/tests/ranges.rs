//! Byte ranges of identified elements (the Python twin is tested against
//! these in tests/test_ranges.py).

use ddi2sdmx_core::ranges::element_ranges;

fn ids(data: &[u8]) -> Vec<(String, u64, u64)> {
    element_ranges(data).expect("indexed")
}

#[test]
fn empty_and_full_elements() {
    let got = ids(br#"<a><b id="x"/><c id="y" z="a>b"/></a>"#);
    assert_eq!(got, vec![("x".into(), 3, 14), ("y".into(), 14, 33)]);
}

#[test]
fn reusable_id_child_wins_and_references_are_skipped() {
    let data = br#"<a xmlns:r="ddi:reusable:3_3"><v id="attr"><r:ID> V1 </r:ID><r:VariableReference><r:ID>V9</r:ID></r:VariableReference></v></a>"#;
    let got = ids(data);
    assert_eq!(got.len(), 1);
    assert_eq!(got[0].0, "V1");
    let (start, end) = (got[0].1 as usize, got[0].2 as usize);
    assert!(data[start..end].starts_with(b"<v ") && data[start..end].ends_with(b"</v>"));
}

#[test]
fn byte_order_mark_counts() {
    assert_eq!(ids(b"\xEF\xBB\xBF<a ID=\"q\"/>"), vec![("q".into(), 3, 14)]);
}

#[test]
fn refuses_what_python_should_index() {
    assert!(element_ranges(b"<!DOCTYPE a><a id=\"x\"/>").is_err());
    assert!(element_ranges(b"<a id=\"\xE9\"/>").is_err());
    assert!(element_ranges(b"<?xml version=\"1.0\" encoding=\"latin1\"?><a/>").is_err());
    assert!(element_ranges(b"<a id=\"x\">").is_err());
    assert!(element_ranges(b"").is_err());
    assert!(element_ranges(b"<a/><b/>").is_err());
    assert!(element_ranges(b"text<a/>").is_err());
}
