//! Byte ranges of the identified elements of a DDI file, for provenance.
//!
//! An element is *identified* by the text of its `ID` child in a DDI
//! reusable namespace (`ddi:reusable:3_x`, DDI-L 3.2 and 3.3), else by
//! its `id` attribute (DDI-L 3.1), else by its `ID` attribute
//! (DDI-Codebook). `...Reference` elements only point at an item and
//! are skipped. Each range runs from the `<` of the start tag to just
//! after the `>` of the end tag, in bytes of the file as given (a UTF-8
//! byte order mark counts).
//!
//! The Python twin is `ddi2sdmx.provenance.ranges._python_ranges`
//! (expat); the two must agree on every file this one accepts.

use std::borrow::Cow;

use quick_xml::events::{BytesStart, Event};
use quick_xml::name::ResolveResult;
use quick_xml::NsReader;

use crate::xml::py_strip;

/// One identified element: its ID and byte range, in the order the
/// elements end.
pub type Range = (String, u64, u64);

struct Frame {
    start: u64,
    /// This element is an `ID` in a reusable namespace: its text names
    /// the parent.
    is_id: bool,
    is_reference: bool,
    id_text: String,
    child_id: Option<String>,
    attr_id: Option<String>,
}

fn attr_id(e: &BytesStart<'_>) -> Result<Option<String>, String> {
    let mut lower = None;
    let mut upper = None;
    for attr in e.attributes().with_checks(true) {
        let attr = attr.map_err(|e| e.to_string())?;
        let key: &str = attr.key.as_ref();
        if key == "id" || key == "ID" {
            let value = attr
                .normalized_value(quick_xml::XmlVersion::Implicit1_0)
                .map_err(|e| e.to_string())?
                .into_owned();
            if key == "id" {
                lower = Some(value);
            } else {
                upper = Some(value);
            }
        }
    }
    Ok(lower.or(upper))
}

/// The byte ranges of every identified element of `data`.
///
/// `Err` when Python should index the file instead: not UTF-8, a
/// DOCTYPE, another declared encoding, or markup quick-xml refuses.
pub fn element_ranges(data: &[u8]) -> Result<Vec<Range>, String> {
    let bom = if data.starts_with(b"\xEF\xBB\xBF") {
        3
    } else {
        0
    };
    let body = &data[bom..];
    let text = simdutf8::basic::from_utf8(body).map_err(|_| "not UTF-8".to_string())?;
    let mut reader = NsReader::from_str(text);
    {
        let config = reader.config_mut();
        config.expand_empty_elements = false;
        config.check_end_names = true;
        config.allow_unmatched_ends = false;
        config.trim_text_start = false;
        config.trim_text_end = false;
    }
    let offset = bom as u64;
    let mut stack: Vec<Frame> = Vec::new();
    // One root element, and nothing but white space, comments and PIs
    // around it: anything else is for expat to judge.
    let mut roots = 0;
    let mut found: Vec<Range> = Vec::new();

    let open =
        |resolved: &ResolveResult<'_>, e: &BytesStart<'_>, start: u64| -> Result<Frame, String> {
            let local = e.local_name();
            let local: &str = local.as_ref();
            let in_reusable = matches!(
                resolved,
                ResolveResult::Bound(ns) if ns.as_ref().starts_with("ddi:reusable:")
            );
            Ok(Frame {
                start,
                is_id: local == "ID" && in_reusable,
                is_reference: local.ends_with("Reference"),
                id_text: String::new(),
                child_id: None,
                attr_id: attr_id(e)?,
            })
        };

    let close = |frame: Frame, end: u64, stack: &mut Vec<Frame>, found: &mut Vec<Range>| {
        if frame.is_id {
            if let Some(parent) = stack.last_mut() {
                if parent.child_id.is_none() {
                    parent.child_id = Some(py_strip(&frame.id_text).to_string());
                }
            }
            return;
        }
        if frame.is_reference {
            return;
        }
        if let Some(id) = frame.child_id.or(frame.attr_id) {
            if !id.is_empty() {
                found.push((id, frame.start, end));
            }
        }
    };

    loop {
        let before = reader.buffer_position() + offset;
        let (resolved, event) = reader.read_resolved_event().map_err(|e| e.to_string())?;
        match event {
            Event::Start(e) => {
                if stack.is_empty() {
                    roots += 1;
                    if roots > 1 {
                        return Err("a second root element".into());
                    }
                }
                let frame = open(&resolved, &e, before)?;
                stack.push(frame);
            }
            Event::Empty(e) => {
                if stack.is_empty() {
                    roots += 1;
                    if roots > 1 {
                        return Err("a second root element".into());
                    }
                }
                let frame = open(&resolved, &e, before)?;
                let end = reader.buffer_position() + offset;
                close(frame, end, &mut stack, &mut found);
            }
            Event::End(_) => {
                let frame = stack.pop().ok_or("unmatched end tag")?;
                let end = reader.buffer_position() + offset;
                close(frame, end, &mut stack, &mut found);
            }
            Event::Text(t) => {
                if stack.is_empty() && !t.xml10_content().trim().is_empty() {
                    return Err("text outside the root element".into());
                }
                if let Some(top) = stack.last_mut().filter(|f| f.is_id) {
                    top.id_text.push_str(&t.xml10_content());
                }
            }
            Event::CData(c) => {
                if stack.is_empty() {
                    return Err("CDATA outside the root element".into());
                }
                if let Some(top) = stack.last_mut().filter(|f| f.is_id) {
                    let raw = c.into_inner();
                    top.id_text
                        .push_str(&raw.replace("\r\n", "\n").replace('\r', "\n"));
                }
            }
            Event::GeneralRef(r) => {
                if stack.is_empty() {
                    return Err("reference outside the root element".into());
                }
                if let Some(top) = stack.last_mut().filter(|f| f.is_id) {
                    let piece: Cow<'_, str> =
                        match r.resolve_char_ref().map_err(|e| e.to_string())? {
                            Some(c) => Cow::Owned(c.to_string()),
                            None => Cow::Borrowed(match &*r.into_inner() {
                                "amp" => "&",
                                "lt" => "<",
                                "gt" => ">",
                                "apos" => "'",
                                "quot" => "\"",
                                other => return Err(format!("entity &{other};")),
                            }),
                        };
                    top.id_text.push_str(&piece);
                }
            }
            Event::Decl(decl) => {
                if let Some(Ok(enc)) = decl.encoding() {
                    let enc = enc.to_ascii_lowercase();
                    if enc != "utf-8" && enc != "utf8" {
                        return Err("another encoding".into());
                    }
                }
            }
            Event::DocType(_) => return Err("DOCTYPE".into()),
            Event::Comment(_) | Event::PI(_) => {}
            Event::Eof => break,
        }
    }
    if !stack.is_empty() || roots == 0 {
        return Err("no root element, or unclosed elements".into());
    }
    Ok(found)
}
