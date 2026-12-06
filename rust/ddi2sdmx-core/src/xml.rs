//! Streaming XML scan that hands over one small tree per wanted object.
//!
//! This mirrors `ddi2sdmx.parser.fragments.iter_objects` on lxml: only the
//! outermost element of a wanted type is handed over (wanted elements nested
//! in it are part of its tree), and each object knows the agency its
//! enclosing elements declared so far, as lxml's tree does at that moment.
//!
//! Anything this scanner is not sure to read exactly as libxml2 would (a
//! DOCTYPE, another encoding, XML 1.1, an unknown entity, nesting past
//! libxml2's limit, malformed markup) is reported as [`ScanError`]; the
//! Python side then reads the file with lxml instead, so results and error
//! messages stay identical.
//!
//! Each object's tree lives in one arena, reused from object to object,
//! with names and text borrowed from the input wherever they need no
//! unescaping; only the attributes the DDI readers look at are kept.

use std::borrow::Cow;

use quick_xml::events::{BytesStart, Event};
use quick_xml::name::ResolveResult;
use quick_xml::reader::NsReader;
use quick_xml::XmlVersion;

/// `xml:lang`, as lxml spells it.
pub const XML_LANG: &str = "{http://www.w3.org/XML/1998/namespace}lang";
const XML_NS: &str = "http://www.w3.org/XML/1998/namespace";

/// The only attributes [`Node::get`] is asked for.
const KEPT_ATTRIBUTES: [&str; 8] = [
    "id",
    "ID",
    "agency",
    "version",
    "codeValue",
    "value",
    "audienceLanguage",
    "isTemporal",
];

/// libxml2 refuses deeper nesting unless `huge_tree` is on.
const MAX_DEPTH: usize = 256;
/// libxml2's limit for one text node without `huge_tree`.
const MAX_TEXT: usize = 10_000_000;

/// Why the scan stopped.
#[derive(Debug)]
pub enum ScanError {
    /// lxml should read this file instead; the reason is for logs.
    Fallback(String),
    /// More objects than allowed.
    TooManyObjects,
}

fn fallback<T>(why: impl Into<String>) -> Result<T, ScanError> {
    Err(ScanError::Fallback(why.into()))
}

const NONE: u32 = u32::MAX;

/// What a node of the tree is, as libxml2 sees it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Kind {
    Element,
    /// A run of text, CDATA and references (lxml strips CDATA into text).
    Text,
    /// A comment or processing instruction.
    Other,
}

/// One node of an object's tree.
#[derive(Debug)]
struct Item<'a> {
    kind: Kind,
    ns: Option<&'a str>,
    local: &'a str,
    /// Elements: text before the first child node, like lxml's `.text`.
    text: Option<Cow<'a, str>>,
    /// Elements: where the start tag ends. Text: where it ends. Other:
    /// where it starts.
    line: u64,
    first_child: u32,
    last_child: u32,
    prev: u32,
    next: u32,
    /// Range of this element's attributes in [`Tree::attrs`].
    attrs: (u32, u32),
    /// A child node has started: later text is a tail, not `.text`.
    text_closed: bool,
}

/// The nodes of one object; node 0 is the object itself.
#[derive(Debug, Default)]
pub struct Tree<'a> {
    items: Vec<Item<'a>>,
    attrs: Vec<(&'static str, Cow<'a, str>)>,
}

impl<'a> Tree<'a> {
    fn clear(&mut self) {
        self.items.clear();
        self.attrs.clear();
    }

    fn push(&mut self, parent: u32, mut item: Item<'a>) -> u32 {
        let id = self.items.len() as u32;
        if parent != NONE {
            let last = self.items[parent as usize].last_child;
            item.prev = last;
            if last == NONE {
                self.items[parent as usize].first_child = id;
            } else {
                self.items[last as usize].next = id;
            }
            self.items[parent as usize].last_child = id;
        }
        self.items.push(item);
        id
    }

    /// The root element.
    pub fn root(&self) -> Node<'_, 'a> {
        Node { tree: self, id: 0 }
    }
}

/// An element of an object, like an lxml element.
#[derive(Clone, Copy)]
pub struct Node<'t, 'a> {
    tree: &'t Tree<'a>,
    id: u32,
}

impl<'t, 'a> Node<'t, 'a> {
    fn item(&self) -> &'t Item<'a> {
        &self.tree.items[self.id as usize]
    }

    pub fn local(&self) -> &'a str {
        self.item().local
    }

    /// lxml's `.text`.
    pub fn text(&self) -> Option<&'t str> {
        self.item().text.as_deref()
    }

    /// lxml's `sourceline`.
    pub fn line(&self) -> u64 {
        self.item().line
    }

    /// An attribute: one of [`KEPT_ATTRIBUTES`], or [`XML_LANG`].
    pub fn get(&self, key: &str) -> Option<&'t str> {
        debug_assert!(key == XML_LANG || KEPT_ATTRIBUTES.contains(&key));
        let (start, end) = self.item().attrs;
        self.tree.attrs[start as usize..end as usize]
            .iter()
            .find(|(k, _)| *k == key)
            .map(|(_, v)| v.as_ref())
    }

    pub fn is(&self, ns: &str, local: &str) -> bool {
        let item = self.item();
        item.local == local && item.ns == Some(ns)
    }

    /// Child elements, in order.
    pub fn children(&self) -> impl Iterator<Item = Node<'t, 'a>> + 't {
        let tree = self.tree;
        let mut at = self.item().first_child;
        std::iter::from_fn(move || {
            while at != NONE {
                let id = at;
                let item = &tree.items[id as usize];
                at = item.next;
                if item.kind == Kind::Element {
                    return Some(Node { tree, id });
                }
            }
            None
        })
    }

    /// First child with this name (`elem.find("{ns}local")`).
    pub fn find(&self, ns: &str, local: &str) -> Option<Node<'t, 'a>> {
        self.children().find(|c| c.is(ns, local))
    }

    /// Children with this name (`elem.findall("{ns}local")`).
    pub fn findall<'s>(
        &self,
        ns: &'s str,
        local: &'s str,
    ) -> impl Iterator<Item = Node<'t, 'a>> + 's
    where
        't: 's,
    {
        self.children().filter(move |c| c.is(ns, local))
    }

    /// First descendant with this name, in document order
    /// (`elem.find(".//{ns}local")`).
    pub fn find_descendant(&self, ns: &str, local: &str) -> Option<Node<'t, 'a>> {
        for child in self.children() {
            if child.is(ns, local) {
                return Some(child);
            }
            if let Some(found) = child.find_descendant(ns, local) {
                return Some(found);
            }
        }
        None
    }

    /// Descendants with this name, in document order
    /// (`elem.findall(".//{ns}local")`).
    pub fn descendants(&self, ns: &str, local: &str, out: &mut Vec<Node<'t, 'a>>) {
        for child in self.children() {
            if child.is(ns, local) {
                out.push(child);
            }
            child.descendants(ns, local, out);
        }
    }

    /// This element and its descendants matching any name, in document
    /// order (`elem.iter(tag1, tag2)`).
    pub fn iter_matching(&self, names: &[(&str, &str)], out: &mut Vec<Node<'t, 'a>>) {
        if names.iter().any(|(ns, local)| self.is(ns, local)) {
            out.push(*self);
        }
        for child in self.children() {
            child.iter_matching(names, out);
        }
    }

    /// Text of the first child with this name, `""` if it has none
    /// (`elem.findtext("{ns}local")`).
    pub fn findtext(&self, ns: &str, local: &str) -> Option<&'t str> {
        self.find(ns, local).map(|c| c.text().unwrap_or(""))
    }
}

/// What an element outside any object tells its descendants.
#[derive(Debug)]
struct Ancestor {
    agency_attr: Option<String>,
    /// Text of the first `r:Agency` child seen so far.
    agency_child: Option<String>,
    is_agency: bool,
    text: String,
    text_closed: bool,
    /// An object inside this element has already been handed on.
    objects_inside: bool,
}

impl Ancestor {
    /// `node.findtext("{r}Agency") or node.get("agency") or ""`, stripped.
    fn agency(&self) -> String {
        let raw = match &self.agency_child {
            Some(t) if !t.is_empty() => t.as_str(),
            _ => self.agency_attr.as_deref().unwrap_or(""),
        };
        py_strip(raw).to_string()
    }
}

/// Python's `str.strip()` for XML text (identical on legal XML characters).
pub fn py_strip(s: &str) -> &str {
    s.trim_matches(char::is_whitespace)
}

/// `part`, when it lies inside `whole`, with `whole`'s lifetime.
fn reslice<'a>(whole: &'a str, part: &str) -> Option<&'a str> {
    let start = (part.as_ptr() as usize).checked_sub(whole.as_ptr() as usize)?;
    whole.get(start..start.checked_add(part.len())?)
}

/// Keep a borrowed `Cow` borrowed from `whole` where possible.
fn rebind<'a>(whole: &'a str, value: Cow<'_, str>) -> Cow<'a, str> {
    match value {
        Cow::Borrowed(part) => match reslice(whole, part) {
            Some(found) => Cow::Borrowed(found),
            None => Cow::Owned(part.to_string()),
        },
        Cow::Owned(owned) => Cow::Owned(owned),
    }
}

/// Scan `data` and call `on_object` for each outermost element whose
/// namespace is in `namespaces` and local name in `types`, with the
/// agencies of its enclosing elements (innermost first, stripped, empty
/// where none is declared).
pub fn scan<'a>(
    data: &'a [u8],
    namespaces: &'a [String],
    types: &[&str],
    r_ns: &str,
    max_objects: u64,
    mut on_object: impl FnMut(Node<'_, 'a>, &[String]),
) -> Result<(), ScanError> {
    let data = data.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(data);
    if data.starts_with(b"\xFE\xFF")
        || data.starts_with(b"\xFF\xFE")
        || memchr::memchr(0, data).is_some()
    {
        return fallback("UTF-16 or NUL bytes");
    }
    let Ok(text) = simdutf8::basic::from_utf8(data) else {
        return fallback("not UTF-8");
    };
    // XML 1.0 allows no other control character, U+FFFE or U+FFFF
    // anywhere, so one pass over the file replaces a check per text.
    if has_illegal_chars(text) {
        return fallback("a character XML 1.0 does not allow");
    }
    // Without any carriage return, text needs no end-of-line handling.
    let has_cr = memchr::memchr(b'\r', data).is_some();
    let mut reader = NsReader::from_str(text);
    {
        let config = reader.config_mut();
        config.expand_empty_elements = true;
        config.check_comments = true;
        config.check_end_names = true;
        config.allow_unmatched_ends = false;
        config.trim_text_start = false;
        config.trim_text_end = false;
    }

    let mut lines = LineCounter::new(data);
    let mut ancestors: Vec<Ancestor> = Vec::new();
    let mut tree = Tree::default();
    // Open elements of the object being read, innermost last.
    let mut open: Vec<u32> = Vec::new();
    let mut outer: Vec<String> = Vec::new();
    let mut objects: u64 = 0;
    let mut seen_root = false;
    let mut root_closed = false;
    // Length of the current run of character data, as one libxml2 text node.
    let mut run: usize = 0;

    loop {
        let event_start = reader.buffer_position() as usize;
        let (resolved, event) = match reader.read_resolved_event() {
            Ok((resolved, event)) => {
                let ns = match (&event, resolved) {
                    (Event::Start(_), ResolveResult::Bound(ns)) => Some(
                        namespaces
                            .iter()
                            .find(|known| known.as_str() == ns.0)
                            .map(String::as_str),
                    ),
                    (Event::Start(_), ResolveResult::Unbound) => Some(None),
                    (Event::Start(_) | Event::End(_), ResolveResult::Unknown(p)) => {
                        return fallback(format!("undeclared prefix {p}"))
                    }
                    _ => None,
                };
                (ns, event)
            }
            Err(e) => return fallback(format!("{e}")),
        };
        let depth = ancestors.len() + open.len();
        match &event {
            Event::Text(t) => run += t.len(),
            Event::CData(c) => run += c.len(),
            Event::GeneralRef(_) => run += 1,
            _ => run = 0,
        }
        if run > MAX_TEXT {
            return fallback("text node larger than libxml2 allows");
        }
        match event {
            Event::Start(start) => {
                let Some(ns) = resolved else {
                    return fallback("start tag without a namespace answer");
                };
                if root_closed {
                    return fallback("content after the root element");
                }
                seen_root = true;
                if depth + 1 > MAX_DEPTH {
                    return fallback("nesting deeper than libxml2 allows");
                }
                let local = local_name(text, &start)?;
                let parent = open.last().copied().unwrap_or(NONE);
                let inside = parent != NONE;
                if inside || (ns.is_some() && types.contains(&local)) {
                    // Lines are counted only where they are used: in objects.
                    let before = lines.upto(event_start);
                    let line = lines.upto(reader.buffer_position() as usize);
                    if inside {
                        close_run(&mut tree, parent, before);
                    } else if let Some(anc) = ancestors.last_mut() {
                        anc.text_closed = true;
                    }
                    let first_attr = tree.attrs.len() as u32;
                    attributes(text, &reader, &start, Some(&mut tree.attrs))?;
                    let item = Item {
                        kind: Kind::Element,
                        ns,
                        local,
                        text: None,
                        line,
                        first_child: NONE,
                        last_child: NONE,
                        prev: NONE,
                        next: NONE,
                        attrs: (first_attr, tree.attrs.len() as u32),
                        text_closed: false,
                    };
                    open.push(tree.push(parent, item));
                } else {
                    let agency_attr = attributes(text, &reader, &start, None)?;
                    if let Some(anc) = ancestors.last_mut() {
                        anc.text_closed = true;
                    }
                    ancestors.push(Ancestor {
                        agency_attr,
                        agency_child: None,
                        is_agency: local == "Agency" && ns == Some(r_ns),
                        text: String::new(),
                        text_closed: false,
                        objects_inside: false,
                    });
                }
            }
            Event::End(_) => {
                if let Some(id) = open.pop() {
                    let at = lines.upto(event_start);
                    close_run(&mut tree, id, at);
                    let item = &mut tree.items[id as usize];
                    if item.text.as_deref() == Some("") {
                        item.text = None;
                    }
                    if open.is_empty() {
                        objects += 1;
                        if objects > max_objects {
                            return Err(ScanError::TooManyObjects);
                        }
                        if at >= SATURATED {
                            fix_lines(&mut tree)?;
                        }
                        outer.clear();
                        outer.extend(ancestors.iter().rev().map(Ancestor::agency));
                        on_object(tree.root(), &outer);
                        tree.clear();
                        for anc in &mut ancestors {
                            anc.objects_inside = true;
                        }
                    }
                } else if let Some(done) = ancestors.pop() {
                    if done.is_agency {
                        if let Some(parent) = ancestors.last_mut() {
                            if parent.agency_child.is_none() {
                                // lxml's findtext sees an r:Agency after the
                                // objects it applies to; a stream cannot.
                                if parent.objects_inside && !done.text.is_empty() {
                                    return fallback("an r:Agency after the objects it names");
                                }
                                parent.agency_child = Some(done.text);
                            }
                        }
                    }
                } else {
                    return fallback("unmatched end tag");
                }
                if open.is_empty() && ancestors.is_empty() {
                    root_closed = true;
                }
            }
            Event::Text(t) => {
                if memchr::memchr(b'>', t.as_bytes()).is_some() && t.contains("]]>") {
                    return fallback("']]>' in text");
                }
                let content = rebind(
                    text,
                    if has_cr {
                        t.xml10_content()
                    } else {
                        t.into_inner()
                    },
                );
                add_text(
                    &mut tree,
                    &open,
                    &mut ancestors,
                    content,
                    depth,
                    seen_root,
                    root_closed,
                )?;
            }
            Event::CData(c) => {
                if depth == 0 {
                    return fallback("CDATA outside the root element");
                }
                let content = Cow::Owned(normalize_eols(&c.into_inner()));
                add_text(
                    &mut tree,
                    &open,
                    &mut ancestors,
                    content,
                    depth,
                    seen_root,
                    root_closed,
                )?;
            }
            Event::GeneralRef(r) => {
                if depth == 0 {
                    return fallback("reference outside the root element");
                }
                let content: Cow<'a, str> = match r.resolve_char_ref() {
                    Ok(Some(c)) if is_xml_char(c) => Cow::Owned(c.to_string()),
                    Ok(Some(_)) => return fallback("character reference to an illegal character"),
                    Ok(None) => Cow::Borrowed(match &*r.into_inner() {
                        "amp" => "&",
                        "lt" => "<",
                        "gt" => ">",
                        "apos" => "'",
                        "quot" => "\"",
                        other => return fallback(format!("entity &{other};")),
                    }),
                    Err(e) => return fallback(format!("{e}")),
                };
                add_text(
                    &mut tree,
                    &open,
                    &mut ancestors,
                    content,
                    depth,
                    seen_root,
                    root_closed,
                )?;
            }
            Event::Comment(_) | Event::PI(_) => {
                match &event {
                    Event::Comment(c) if c.ends_with('-') => {
                        return fallback("comment ending in '-'");
                    }
                    Event::PI(pi) => check_pi(pi)?,
                    _ => {}
                }
                // A comment or PI is a child node: it ends lxml's `.text`.
                if let Some(&parent) = open.last() {
                    let at = lines.upto(event_start);
                    close_run(&mut tree, parent, at);
                    tree.push(parent, leaf(Kind::Other, at));
                } else if let Some(anc) = ancestors.last_mut() {
                    anc.text_closed = true;
                }
            }
            Event::Decl(decl) => {
                if event_start != 0 || !strict_declaration(text) {
                    return fallback("XML declaration lxml must judge");
                }
                let version = decl
                    .version()
                    .map_err(|e| ScanError::Fallback(format!("{e}")))?;
                if &*version != "1.0" {
                    return fallback("not XML 1.0");
                }
                if let Some(Ok(enc)) = decl.encoding() {
                    let enc = enc.to_ascii_lowercase();
                    if enc != "utf-8" && enc != "utf8" {
                        return fallback(format!("encoding {enc}"));
                    }
                }
            }
            Event::DocType(_) => return fallback("DOCTYPE"),
            Event::Eof => break,
            Event::Empty(_) => return fallback("unexpected empty element event"),
        }
    }
    if !seen_root || !open.is_empty() || !ancestors.is_empty() {
        return fallback("no root element, or unclosed elements");
    }
    Ok(())
}

fn leaf<'a>(kind: Kind, line: u64) -> Item<'a> {
    Item {
        kind,
        ns: None,
        local: "",
        text: None,
        line,
        first_child: NONE,
        last_child: NONE,
        prev: NONE,
        next: NONE,
        attrs: (0, 0),
        text_closed: true,
    }
}

/// A child node starts in `parent`: its `.text` is complete, and a text
/// run in progress ends at `line`.
fn close_run(tree: &mut Tree<'_>, parent: u32, line: u64) {
    let item = &mut tree.items[parent as usize];
    item.text_closed = true;
    let last = item.last_child;
    if last != NONE {
        let kid = &mut tree.items[last as usize];
        if kid.kind == Kind::Text && !kid.text_closed {
            kid.line = line;
            kid.text_closed = true;
        }
    }
}

fn add_text<'a>(
    tree: &mut Tree<'a>,
    open: &[u32],
    ancestors: &mut [Ancestor],
    content: Cow<'a, str>,
    depth: usize,
    seen_root: bool,
    root_closed: bool,
) -> Result<(), ScanError> {
    if depth == 0 || root_closed || !seen_root {
        if !content
            .bytes()
            .all(|c| matches!(c, b' ' | b'\t' | b'\n' | b'\r'))
        {
            return fallback("text outside the root element");
        }
        return Ok(());
    }
    if let Some(&id) = open.last() {
        if content.is_empty() {
            return Ok(());
        }
        let last = tree.items[id as usize].last_child;
        let in_run = last != NONE && {
            let kid = &tree.items[last as usize];
            kid.kind == Kind::Text && !kid.text_closed
        };
        if !in_run {
            let mut run = leaf(Kind::Text, 0);
            run.text_closed = false;
            tree.push(id, run);
        }
        let item = &mut tree.items[id as usize];
        if item.first_child == item.last_child && !item.text_closed {
            item.text = Some(match item.text.take() {
                None => content,
                Some(mut so_far) => {
                    so_far.to_mut().push_str(&content);
                    so_far
                }
            });
        }
    } else if let Some(anc) = ancestors.last_mut() {
        if anc.is_agency && !anc.text_closed {
            anc.text.push_str(&content);
        }
    }
    Ok(())
}

/// C0 controls other than tab, newline and carriage return, U+FFFE and
/// U+FFFF are not XML characters (UTF-8 text cannot hold surrogates).
fn has_illegal_chars(s: &str) -> bool {
    let bytes = s.as_bytes();
    // No early exit inside a chunk, so the compiler can vectorise it.
    let control = bytes.chunks(4096).any(|chunk| {
        chunk.iter().fold(false, |bad, &b| {
            bad | ((b < 0x20) & (b != b'\t') & (b != b'\n') & (b != b'\r'))
        })
    });
    control
        || memchr::memmem::find(bytes, "\u{FFFE}".as_bytes()).is_some()
        || memchr::memmem::find(bytes, "\u{FFFF}".as_bytes()).is_some()
}

fn is_xml_char(c: char) -> bool {
    matches!(c, '\u{9}' | '\u{A}' | '\u{D}' | '\u{20}'..='\u{D7FF}' | '\u{E000}'..='\u{FFFD}' | '\u{10000}'..='\u{10FFFF}')
}

fn is_name_start(c: char) -> bool {
    matches!(c, 'A'..='Z' | '_' | 'a'..='z' | '\u{C0}'..='\u{D6}' | '\u{D8}'..='\u{F6}'
        | '\u{F8}'..='\u{2FF}' | '\u{370}'..='\u{37D}' | '\u{37F}'..='\u{1FFF}' | '\u{200C}'..='\u{200D}'
        | '\u{2070}'..='\u{218F}' | '\u{2C00}'..='\u{2FEF}' | '\u{3001}'..='\u{D7FF}'
        | '\u{F900}'..='\u{FDCF}' | '\u{FDF0}'..='\u{FFFD}' | '\u{10000}'..='\u{EFFFF}')
}

fn is_name_char(c: char) -> bool {
    is_name_start(c)
        || matches!(c, '-' | '.' | '0'..='9' | '\u{B7}' | '\u{300}'..='\u{36F}' | '\u{203F}'..='\u{2040}')
}

const START: u8 = 2;
const NAME: u8 = 1;
/// ASCII name characters: [`START`] can begin a name, [`NAME`] continue it.
const NAME_BYTES: [u8; 256] = {
    let mut table = [0u8; 256];
    let mut b = 0;
    while b < 128 {
        let c = b as u8;
        table[b] = if c.is_ascii_alphabetic() || c == b'_' {
            START
        } else if c.is_ascii_digit() || c == b'-' || c == b'.' {
            NAME
        } else {
            0
        };
        b += 1;
    }
    table
};

/// A namespace-well-formed XML name: `local` or `prefix:local`.
fn check_name(name: &str) -> Result<(), ScanError> {
    let bytes = name.as_bytes();
    // Fast path for the ASCII names real files use: one table lookup a byte.
    if let Some((&first, rest)) = bytes.split_first() {
        if NAME_BYTES[first as usize] == START {
            let mut colons = 0;
            let mut after_colon = false;
            let mut ok = true;
            for &b in rest {
                let class = NAME_BYTES[b as usize];
                if b == b':' {
                    colons += 1;
                    after_colon = true;
                } else if after_colon {
                    ok &= class == START;
                    after_colon = false;
                } else {
                    ok &= class != 0;
                }
            }
            if ok && colons <= 1 && !after_colon {
                return Ok(());
            }
        }
    }
    if bytes.is_ascii() {
        return fallback(format!("bad name {name:?}"));
    }
    let valid = |part: &str| {
        let mut chars = part.chars();
        chars.next().is_some_and(is_name_start) && chars.all(is_name_char)
    };
    let mut parts = name.split(':');
    let first = parts.next().unwrap_or_default();
    let second = parts.next();
    if valid(first) && second.is_none_or(valid) && parts.next().is_none() {
        return Ok(());
    }
    fallback(format!("bad name {name:?}"))
}

fn local_name<'a>(whole: &'a str, start: &BytesStart<'_>) -> Result<&'a str, ScanError> {
    let name = start.name();
    check_name(name.as_ref())?;
    let local = start.local_name();
    reslice(whole, local.as_ref()).ok_or_else(|| ScanError::Fallback("name not borrowed".into()))
}

/// Check every attribute; push the kept ones into `kept` (when given);
/// return the `agency` attribute.
fn attributes<'a>(
    whole: &'a str,
    reader: &NsReader<&[u8]>,
    start: &BytesStart<'_>,
    mut kept: Option<&mut Vec<(&'static str, Cow<'a, str>)>>,
) -> Result<Option<String>, ScanError> {
    let mut agency = None;
    if !attributes_spaced(start.attributes_raw()) {
        return fallback("attributes not separated by white space");
    }
    let mut attrs = start.attributes();
    attrs.with_checks(true);
    for attr in attrs {
        let attr = match attr {
            Ok(a) => a,
            Err(e) => return fallback(format!("{e}")),
        };
        let key: &str = attr.key.as_ref();
        check_name(key)?;
        if attr.value.contains('<') {
            return fallback("'<' in an attribute value");
        }
        let is_xmlns = key == "xmlns" || key.starts_with("xmlns:");
        let (resolved, local) = reader.resolver().resolve_attribute(attr.key);
        let name: Option<&'static str> = match resolved {
            ResolveResult::Unbound => KEPT_ATTRIBUTES
                .iter()
                .copied()
                .find(|k| *k == local.as_ref()),
            ResolveResult::Bound(ns) if ns.0 == XML_NS && local.as_ref() == "lang" => {
                Some(XML_LANG)
            }
            ResolveResult::Bound(_) => None,
            ResolveResult::Unknown(p) if !is_xmlns => {
                return fallback(format!("undeclared prefix {p}"))
            }
            ResolveResult::Unknown(_) => None,
        };
        let needs_work = attr.value.contains(['&', '\t', '\n', '\r']);
        let value: Cow<'_, str> = if needs_work {
            match attr.normalized_value(XmlVersion::Implicit1_0) {
                Ok(v) => v,
                Err(e) => return fallback(format!("{e}")),
            }
        } else {
            Cow::Borrowed(attr.value.as_ref())
        };
        // Raw characters were checked with the whole file; references were not.
        if needs_work && value.chars().any(|c| !is_xml_char(c)) {
            return fallback("illegal character in an attribute");
        }
        if is_xmlns {
            // libxml2 rejects namespace names that are not URIs.
            if !plain_uri(&value) || (key != "xmlns" && value.is_empty()) {
                return fallback("a namespace name only lxml can judge");
            }
            continue;
        }
        if name == Some("agency") {
            agency = Some(value.to_string());
        }
        if let (Some(kept), Some(name)) = (kept.as_deref_mut(), name) {
            kept.push((name, rebind(whole, value)));
        }
    }
    Ok(agency)
}

/// After each quoted value, white space or the end of the tag.
fn attributes_spaced(raw: &str) -> bool {
    let bytes = raw.as_bytes();
    let mut quote = None;
    for (i, &b) in bytes.iter().enumerate() {
        match quote {
            Some(q) if b == q => {
                quote = None;
                if let Some(&next) = bytes.get(i + 1) {
                    if !matches!(next, b' ' | b'\t' | b'\r' | b'\n' | b'/') {
                        return false;
                    }
                }
            }
            Some(_) => {}
            None if b == b'"' || b == b'\'' => quote = Some(b),
            None => {}
        }
    }
    true
}

/// A namespace name that is clearly a URI (RFC 3986) to libxml2: ASCII
/// URI characters, valid `%` escapes, and a well-formed scheme if any.
/// Anything else is left to lxml.
fn plain_uri(value: &str) -> bool {
    let bytes = value.as_bytes();
    let allowed = |b: u8| b.is_ascii_alphanumeric() || b"-._~:/?#@!$&'()*+,;=%".contains(&b);
    if !bytes.iter().all(|&b| allowed(b)) {
        return false;
    }
    // A fragment cannot hold another '#' (RFC 3986), and libxml2 checks.
    if bytes.iter().filter(|&&b| b == b'#').count() > 1 {
        return false;
    }
    for (i, &b) in bytes.iter().enumerate() {
        if b == b'%'
            && !(bytes.get(i + 1).is_some_and(u8::is_ascii_hexdigit)
                && bytes.get(i + 2).is_some_and(u8::is_ascii_hexdigit))
        {
            return false;
        }
    }
    let first_end = bytes.iter().position(|b| b":/?#".contains(b));
    if let Some(end) = first_end {
        if bytes[end] == b':' {
            let scheme = &bytes[..end];
            return scheme.first().is_some_and(u8::is_ascii_alphabetic)
                && scheme
                    .iter()
                    .all(|&b| b.is_ascii_alphanumeric() || b"+-.".contains(&b));
        }
    }
    true
}

/// The XML declaration at the start of `text`, checked to the letter of
/// the XML 1.0 grammar (quick-xml is lenient there; libxml2 is not).
fn strict_declaration(text: &str) -> bool {
    let Some(rest) = text.strip_prefix("<?xml") else {
        return false;
    };
    let Some(end) = rest.find("?>") else {
        return false;
    };
    let mut s = &rest[..end];
    let space = |s: &str| s.len() - s.trim_start_matches([' ', '\t', '\r', '\n']).len();
    let pseudo =
        |s: &mut &str, name: &str, check: &dyn Fn(&str) -> bool, required: bool| -> Option<bool> {
            let n = space(s);
            let after = &s[n..];
            let Some(after) = after.strip_prefix(name) else {
                return if required { None } else { Some(false) };
            };
            if n == 0 {
                return None;
            }
            let after = after
                .trim_start_matches([' ', '\t', '\r', '\n'])
                .strip_prefix('=')?;
            let after = after.trim_start_matches([' ', '\t', '\r', '\n']);
            let quote = after.chars().next().filter(|c| *c == '"' || *c == '\'')?;
            let body = &after[1..];
            let close = body.find(quote)?;
            if !check(&body[..close]) {
                return None;
            }
            *s = &body[close + 1..];
            Some(true)
        };
    let enc_name = |v: &str| {
        let mut chars = v.chars();
        chars.next().is_some_and(|c| c.is_ascii_alphabetic())
            && chars.all(|c| c.is_ascii_alphanumeric() || "._-".contains(c))
    };
    if pseudo(&mut s, "version", &|v| v == "1.0", true) != Some(true) {
        return false;
    }
    if pseudo(&mut s, "encoding", &enc_name, false).is_none() {
        return false;
    }
    if pseudo(&mut s, "standalone", &|v| v == "yes" || v == "no", false).is_none() {
        return false;
    }
    s.trim_start_matches([' ', '\t', '\r', '\n']).is_empty()
}

/// A processing instruction: its target must be a name, not `xml`.
fn check_pi(pi: &str) -> Result<(), ScanError> {
    let target = pi.split([' ', '\t', '\r', '\n']).next().unwrap_or("");
    check_name(target)?;
    if target.contains(':') || target.eq_ignore_ascii_case("xml") {
        return fallback("processing instruction target lxml must judge");
    }
    Ok(())
}

/// XML 1.0 end-of-line handling: `\r\n` and `\r` become `\n`.
fn normalize_eols(s: &str) -> String {
    if !s.contains('\r') {
        return s.to_string();
    }
    s.replace("\r\n", "\n").replace('\r', "\n")
}

/// Line numbers as libxml2 counts them: only `\n` ends a line.
struct LineCounter<'a> {
    data: &'a [u8],
    pos: usize,
    line: u64,
}

impl<'a> LineCounter<'a> {
    fn new(data: &'a [u8]) -> Self {
        Self {
            data,
            pos: 0,
            line: 1,
        }
    }

    /// Line of the byte at `pos` (positions only move forward).
    fn upto(&mut self, pos: usize) -> u64 {
        let pos = pos.min(self.data.len());
        if pos > self.pos {
            let chunk = &self.data[self.pos..pos];
            self.line += if chunk.len() < 256 {
                chunk.iter().fold(0u64, |n, &b| n + u64::from(b == b'\n'))
            } else {
                memchr::memchr_iter(b'\n', chunk).count() as u64
            };
            self.pos = pos;
        }
        self.line
    }
}

/// libxml2 keeps an element's line in 16 bits: from line 65535 on,
/// lxml's `sourceline` comes from `xmlGetLineNo`, which looks at the
/// first child, else the next or previous sibling, at most 5 levels
/// deep. Text nodes keep their full line (where they end).
const SATURATED: u64 = 65535;

/// Replace each element's line with the one lxml reports.
fn fix_lines(tree: &mut Tree<'_>) -> Result<(), ScanError> {
    let root = &tree.items[0];
    if root.line >= SATURATED && root.first_child == NONE {
        // Its siblings are not in lxml's tree yet, or already released.
        return fallback("childless object past line 65535");
    }
    let mut found = Vec::new();
    for (id, item) in tree.items.iter().enumerate() {
        if item.kind == Kind::Element && item.line >= SATURATED {
            let line = node_line(tree, id as u32, 0)?;
            found.push((id, if line < 0 { SATURATED } else { line as u64 }));
        }
    }
    for (id, line) in found {
        tree.items[id].line = line;
    }
    Ok(())
}

/// `xmlGetLineNoInternal`.
fn node_line(tree: &Tree<'_>, id: u32, depth: u32) -> Result<i64, ScanError> {
    if depth >= 5 {
        return Ok(-1);
    }
    let item = &tree.items[id as usize];
    let stored = item.line.min(SATURATED) as i64;
    let sat = SATURATED as i64;
    if item.kind == Kind::Text {
        // Text keeps its full line (BIG_LINES), so no recursion.
        return Ok(item.line as i64);
    }
    if item.kind == Kind::Other && item.line < SATURATED {
        return fallback("comment or PI just before line 65535");
    }
    let mut found = -1;
    if stored == sat {
        found = if item.kind == Kind::Element && item.first_child != NONE {
            node_line(tree, item.first_child, depth + 1)?
        } else if item.next != NONE {
            node_line(tree, item.next, depth + 1)?
        } else if item.prev != NONE {
            node_line(tree, item.prev, depth + 1)?
        } else {
            -1
        };
    }
    Ok(if found == -1 || found == sat {
        stored
    } else {
        found
    })
}
