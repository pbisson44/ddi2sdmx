//! `cargo run --release --example bench -- FILE`: time one read.
use std::collections::HashMap;
use std::time::Instant;

use ddi2sdmx_core::ddi::{parse_lifecycle, Ns};

fn main() {
    let path = std::env::args().nth(1).expect("FILE");
    let data = std::fs::read(&path).expect("readable file");
    let map: HashMap<String, String> = [
        ("r", "ddi:reusable:3_3"),
        ("lp", "ddi:logicalproduct:3_3"),
        ("pi", "ddi:physicalinstance:3_3"),
        ("dc", "ddi:datacollection:3_3"),
        ("cc", "ddi:conceptualcomponent:3_3"),
        ("inst", "ddi:instance:3_3"),
    ]
    .into_iter()
    .map(|(k, v)| (k.to_string(), v.to_string()))
    .collect();
    let ns = Ns::from_map(&map).expect("namespaces");
    let start = Instant::now();
    let types = [
        "Variable",
        "CodeList",
        "CodeScheme",
        "Category",
        "Concept",
        "QuestionItem",
        "PhysicalInstance",
        "DataRelationship",
    ];
    let mut count = 0usize;
    ddi2sdmx_core::xml::scan(&data, &ns.all, &types, &ns.r, u64::MAX, |node, _| {
        count += node.children().count()
    })
    .expect("scan");
    println!(
        "trees only: {:.3} s ({count})",
        start.elapsed().as_secs_f64()
    );
    let start = Instant::now();
    let doc = parse_lifecycle(&data, &ns, Some("en"), u64::MAX).expect("parsed");
    let parsed = start.elapsed().as_secs_f64();
    let json = serde_json::to_vec(&doc).expect("json");
    println!("parse {parsed:.3} s");
    println!(
        "{} variables, {} JSON bytes in {:.3} s",
        doc.variables.len(),
        json.len(),
        start.elapsed().as_secs_f64()
    );
}
