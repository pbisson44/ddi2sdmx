//! How fast quick-xml alone reads a file (no tree, no checks).
use std::time::Instant;
fn main() {
    let path = std::env::args().nth(1).expect("FILE");
    let data = std::fs::read_to_string(&path).expect("UTF-8 file");
    for ns in [false, true] {
        let start = Instant::now();
        let mut n = 0u64;
        if ns {
            let mut r = quick_xml::reader::NsReader::from_str(&data);
            r.config_mut().expand_empty_elements = true;
            while !matches!(
                r.read_resolved_event().expect("xml").1,
                quick_xml::events::Event::Eof
            ) {
                n += 1;
            }
        } else {
            let mut r = quick_xml::reader::Reader::from_str(&data);
            while !matches!(r.read_event().expect("xml"), quick_xml::events::Event::Eof) {
                n += 1;
            }
        }
        println!(
            "ns={ns}: {n} events in {:.3} s",
            start.elapsed().as_secs_f64()
        );
    }
    let start = Instant::now();
    let ok = simdutf8::basic::from_utf8(data.as_bytes()).is_ok();
    println!("utf8 check {ok} in {:.3} s", start.elapsed().as_secs_f64());
}
