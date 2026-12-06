//! DDI-L objects into the shared model, as `ddi2sdmx.parser` reads them.
//!
//! Each function here mirrors one Python function of the same name in
//! `ddi2sdmx/parser/` (`variable.py`, `physical.py`, `question.py`,
//! `text.py`, `fragments.py`). The differential tests in
//! `tests/test_core.py` check that both give the same document.

use std::collections::{HashMap, HashSet};

use indexmap::IndexMap;
use serde::Serialize;

use crate::xml::{py_strip, scan, Node, ScanError, XML_LANG};

pub type Texts = IndexMap<String, String>;

#[derive(Serialize, Debug, Default)]
pub struct Code {
    pub value: String,
    pub label: String,
    pub sdmx_name: String,
    pub category_ref: String,
    pub parent: String,
    pub labels: Texts,
    pub urn: String,
    pub line: u64,
}

#[derive(Serialize, Debug, Default)]
pub struct CodeList {
    pub id: String,
    pub label: String,
    pub codes: Vec<Code>,
    pub labels: Texts,
    pub urn: String,
    pub line: u64,
}

#[derive(Serialize, Debug, Default)]
pub struct Concept {
    pub id: String,
    pub name: String,
    pub label: String,
    pub description: String,
    pub labels: Texts,
    pub descriptions: Texts,
}

#[derive(Serialize, Debug, Default)]
pub struct Variable {
    pub id: String,
    pub name: String,
    pub label: String,
    pub concept_ref: Option<String>,
    pub codelist_ref: Option<String>,
    pub question_ref: Option<String>,
    pub representation_type: String,
    pub labels: Texts,
    pub temporal: bool,
    pub urn: String,
    pub line: u64,
}

#[derive(Serialize, Debug, Default)]
pub struct QuestionItem {
    pub id: String,
    pub text: String,
    pub texts: Texts,
}

#[derive(Serialize, Debug, Default)]
pub struct DataRelationship {
    pub id: String,
    pub variable_refs: Vec<String>,
}

#[derive(Serialize, Debug, Default)]
pub struct PhysicalInstance {
    pub id: String,
    pub label: String,
    pub agency: String,
    pub data_relationships: Vec<DataRelationship>,
    pub variable_refs: Vec<String>,
    pub dr_ref_ids: Vec<String>,
    pub labels: Texts,
}

#[derive(Serialize, Debug, Default)]
pub struct DdiDocument {
    pub physical_instances: Vec<PhysicalInstance>,
    pub variables: Vec<Variable>,
    pub codelists: Vec<CodeList>,
    pub concepts: IndexMap<String, Concept>,
    pub questions: IndexMap<String, QuestionItem>,
    pub data_relationships: IndexMap<String, DataRelationship>,
}

/// The namespaces of one DDI-L version, as `build_ns` gives them.
pub struct Ns {
    pub r: String,
    pub lp: String,
    pub pi: String,
    pub dc: String,
    pub cc: String,
    pub all: Vec<String>,
}

impl Ns {
    pub fn from_map(map: &HashMap<String, String>) -> Option<Self> {
        let get = |k: &str| map.get(k).cloned();
        Some(Self {
            r: get("r")?,
            lp: get("lp")?,
            pi: get("pi")?,
            dc: get("dc")?,
            cc: get("cc").unwrap_or_default(),
            all: {
                let mut all: Vec<String> = map.values().cloned().collect();
                all.sort();
                all.dedup();
                all
            },
        })
    }
}

const CODELIST_TYPES: [&str; 2] = ["CodeList", "CodeScheme"];
const DOCUMENT_TYPES: [&str; 8] = [
    "Variable",
    "CodeList",
    "CodeScheme",
    "Category",
    "Concept",
    "QuestionItem",
    "PhysicalInstance",
    "DataRelationship",
];

/// `parse_document`: read every object ddi2sdmx needs from `data`.
pub fn parse_lifecycle(
    data: &[u8],
    ns: &Ns,
    lang: Option<&str>,
    max_objects: u64,
) -> Result<DdiDocument, ScanError> {
    let mut doc = DdiDocument::default();
    let mut categories: HashMap<String, (String, String)> = HashMap::new();
    let mut category_texts: HashMap<String, Texts> = HashMap::new();
    scan(
        data,
        &ns.all,
        &DOCUMENT_TYPES,
        &ns.r,
        max_objects,
        |elem: Node<'_, '_>, outer: &[String]| match elem.local() {
            "Variable" => {
                if let Some(v) = parse_variable(elem, outer, ns, lang) {
                    doc.variables.push(v);
                }
            }
            name if CODELIST_TYPES.contains(&name) => {
                if let Some(cl) = parse_codelist(elem, outer, ns, lang) {
                    doc.codelists.push(cl);
                }
            }
            "Category" => {
                let id = elem_id(elem, &ns.r);
                if !id.is_empty() {
                    let name = find_text(elem, &ns.lp, "CategoryName", &ns.r, None);
                    let label = find_text(elem, &ns.r, "Label", &ns.r, lang);
                    categories.insert(id.clone(), (name, label));
                    category_texts.insert(id, find_texts(elem, &ns.r, "Label", &ns.r));
                }
            }
            "Concept" => {
                if let Some(c) = parse_concept(elem, ns, lang) {
                    doc.concepts.insert(c.id.clone(), c);
                }
            }
            "QuestionItem" => {
                if let Some(q) = parse_question(elem, ns, lang) {
                    doc.questions.insert(q.id.clone(), q);
                }
            }
            "DataRelationship" => {
                let dr = parse_dr(elem, ns);
                doc.data_relationships.insert(dr.id.clone(), dr);
            }
            "PhysicalInstance" => doc.physical_instances.push(parse_pi(elem, ns, lang)),
            _ => {}
        },
    )?;
    resolve_code_labels(&mut doc.codelists, &categories, &category_texts);
    Ok(doc)
}

// ---------------------------------------------------------------------------
// text.py
// ---------------------------------------------------------------------------

/// `text_variants`: `(language, text)` pairs of a text element.
fn text_variants(elem: Node<'_, '_>, r: &str) -> Vec<(String, String)> {
    let outer = elem.get(XML_LANG).unwrap_or("");
    let inner: Vec<Node<'_, '_>> = elem
        .findall(r, "Content")
        .chain(elem.findall(r, "String"))
        .collect();
    if !inner.is_empty() {
        return inner
            .into_iter()
            .filter_map(|c| {
                let text = py_strip(c.text()?);
                if text.is_empty() {
                    return None;
                }
                let lang = match c.get(XML_LANG) {
                    Some(l) if !l.is_empty() => l,
                    _ => outer,
                };
                Some((lang.to_string(), text.to_string()))
            })
            .collect();
    }
    match elem.text().map(py_strip) {
        Some(t) if !t.is_empty() => vec![(outer.to_string(), t.to_string())],
        _ => Vec::new(),
    }
}

/// `pick_language`.
fn pick_language<'a>(
    variants: impl Iterator<Item = (&'a str, &'a str)> + Clone,
    lang: Option<&str>,
) -> String {
    let mut first = variants.clone();
    let Some((_, default)) = first.next() else {
        return String::new();
    };
    if let Some(lang) = lang.filter(|l| !l.is_empty()) {
        let wanted = lang.to_lowercase();
        if let Some((_, t)) = variants.clone().find(|(f, _)| f.to_lowercase() == wanted) {
            return t.to_string();
        }
        let primary = wanted.split('-').next().unwrap_or("");
        if let Some((_, t)) = variants
            .clone()
            .find(|(f, _)| f.to_lowercase().split('-').next().unwrap_or("") == primary)
        {
            return t.to_string();
        }
    }
    default.to_string()
}

fn pick_text(texts: &Texts, lang: Option<&str>) -> String {
    pick_language(texts.iter().map(|(k, v)| (k.as_str(), v.as_str())), lang)
}

/// `find_text`.
fn find_text(elem: Node<'_, '_>, ns: &str, local: &str, r: &str, lang: Option<&str>) -> String {
    let variants: Vec<(String, String)> = elem
        .findall(ns, local)
        .flat_map(|c| text_variants(c, r))
        .collect();
    pick_language(variants.iter().map(|(k, v)| (k.as_str(), v.as_str())), lang)
}

/// `find_texts`.
fn find_texts(elem: Node<'_, '_>, ns: &str, local: &str, r: &str) -> Texts {
    let mut texts = Texts::new();
    for child in elem.findall(ns, local) {
        for (lang, text) in text_variants(child, r) {
            texts.entry(lang).or_insert(text);
        }
    }
    texts
}

// ---------------------------------------------------------------------------
// fragments.py
// ---------------------------------------------------------------------------

/// `_elem_id`.
fn elem_id(elem: Node<'_, '_>, r: &str) -> String {
    for key in ["id", "ID"] {
        if let Some(v) = elem.get(key).filter(|v| !v.is_empty()) {
            return v.to_string();
        }
    }
    match elem.find(r, "ID").and_then(|c| c.text()) {
        Some(t) if !t.is_empty() => py_strip(t).to_string(),
        _ => String::new(),
    }
}

/// One element's own agency for `_ddi_urn`, stripped.
fn own_agency(node: Node<'_, '_>, r: &str) -> String {
    let raw = match node.findtext(r, "Agency") {
        Some(t) if !t.is_empty() => t,
        _ => node.get("agency").unwrap_or(""),
    };
    py_strip(raw).to_string()
}

/// `_ddi_urn`: `urn:ddi:agency:id:version`, the agency inherited from
/// the nearest enclosing element that declares one. `inner` holds the
/// node's ancestors inside its object, outermost first.
fn ddi_urn(
    node: Node<'_, '_>,
    inner: &[Node<'_, '_>],
    outer: &[String],
    r: &str,
    obj_id: &str,
) -> String {
    if obj_id.is_empty() {
        return String::new();
    }
    let mut agency = own_agency(node, r);
    for anc in inner.iter().rev() {
        if !agency.is_empty() {
            break;
        }
        agency = own_agency(*anc, r);
    }
    for anc in outer {
        if !agency.is_empty() {
            break;
        }
        agency.clone_from(anc);
    }
    if agency.is_empty() {
        return String::new();
    }
    let version = match node.findtext(r, "Version") {
        Some(t) if !t.is_empty() => t,
        _ => match node.get("version") {
            Some(v) if !v.is_empty() => v,
            _ => "1",
        },
    };
    format!("urn:ddi:{agency}:{obj_id}:{}", py_strip(version))
}

// ---------------------------------------------------------------------------
// variable.py
// ---------------------------------------------------------------------------

/// `_ref_id`.
fn ref_id(elem: Node<'_, '_>, r: &str, tag: &str, tag_ns: &str) -> Option<String> {
    let found = elem.find_descendant(tag_ns, tag)?;
    match found.find(r, "ID").and_then(|c| c.text()) {
        Some(t) if !t.is_empty() => Some(py_strip(t).to_string()),
        _ => None,
    }
}

/// `_parse_variable_elem`.
fn parse_variable(
    elem: Node<'_, '_>,
    outer: &[String],
    ns: &Ns,
    lang: Option<&str>,
) -> Option<Variable> {
    let (r, lp) = (ns.r.as_str(), ns.lp.as_str());
    let var_id = elem_id(elem, r);
    if var_id.is_empty() {
        return None;
    }
    let mut name = find_text(elem, lp, "VariableName", r, None);
    if name.is_empty() {
        name = find_text(elem, r, "VariableName", r, None);
    }
    let labels = find_texts(elem, r, "Label", r);
    let label = pick_text(&labels, lang);
    let rep = elem
        .find(lp, "VariableRepresentation")
        .or_else(|| elem.find(lp, "Representation"))
        .or_else(|| elem.find_descendant(r, "ValueRepresentation"));
    let mut rep_type = "Text";
    if let Some(rep) = rep {
        for (kind, found) in [
            ("Code", "CodeRepresentation"),
            ("Numeric", "NumericRepresentation"),
            ("DateTime", "DateTimeRepresentation"),
        ] {
            if [r, lp].iter().any(|u| rep.find(u, found).is_some()) {
                rep_type = kind;
                break;
            }
        }
    }
    let reference = |tags: &[&str]| -> Option<String> {
        for tag in tags {
            for ns_uri in [r, lp] {
                if let Some(found) = ref_id(elem, r, tag, ns_uri) {
                    if !found.is_empty() {
                        return Some(found);
                    }
                }
            }
        }
        None
    };
    let label = if !label.is_empty() {
        label
    } else if !name.is_empty() {
        name.clone()
    } else {
        var_id.clone()
    };
    Some(Variable {
        urn: ddi_urn(elem, &[], outer, r, &var_id),
        name: if name.is_empty() {
            var_id.clone()
        } else {
            name
        },
        label,
        concept_ref: reference(&["ConceptReference"]),
        codelist_ref: reference(&["CodeListReference", "CodeSchemeReference"]),
        question_ref: reference(&["QuestionReference"]),
        representation_type: rep_type.to_string(),
        labels,
        temporal: matches!(elem.get("isTemporal"), Some("true" | "1")),
        line: elem.line(),
        id: var_id,
    })
}

/// `_parse_codelist_elem`.
fn parse_codelist(
    elem: Node<'_, '_>,
    outer: &[String],
    ns: &Ns,
    lang: Option<&str>,
) -> Option<CodeList> {
    let (r, lp) = (ns.r.as_str(), ns.lp.as_str());
    let cl_id = elem_id(elem, r);
    if cl_id.is_empty() {
        return None;
    }
    let mut labels = find_texts(elem, r, "Label", r);
    if labels.is_empty() {
        if let Some(cit) = elem.find(r, "Citation") {
            labels = find_texts(cit, r, "Title", r);
        }
    }
    for name_tag in ["CodeListName", "CodeSchemeName"] {
        for ns_uri in [r, lp] {
            if labels.is_empty() {
                labels = find_texts(elem, ns_uri, name_tag, r);
            }
        }
    }
    let mut codes = Vec::new();
    collect_codes(elem, &mut vec![elem], outer, ns, "", &mut codes);
    let label = pick_text(&labels, lang);
    Some(CodeList {
        urn: ddi_urn(elem, &[], outer, r, &cl_id),
        label: if label.is_empty() {
            cl_id.clone()
        } else {
            label
        },
        codes,
        labels,
        line: elem.line(),
        id: cl_id,
    })
}

/// `_collect_codes`: codes in document order, nested codes after their
/// parent. `chain` is the path from the object down to `parent`.
fn collect_codes<'t, 'd>(
    parent: Node<'t, 'd>,
    chain: &mut Vec<Node<'t, 'd>>,
    outer: &[String],
    ns: &Ns,
    parent_value: &str,
    out: &mut Vec<Code>,
) {
    let (r, lp) = (ns.r.as_str(), ns.lp.as_str());
    for ns_uri in [lp, r] {
        let found: Vec<Node<'t, 'd>> = parent.children().filter(|c| c.is(ns_uri, "Code")).collect();
        for code_elem in found {
            let Some(mut code) = parse_code(code_elem, chain, outer, ns) else {
                continue;
            };
            code.parent = parent_value.to_string();
            let value = code.value.clone();
            out.push(code);
            chain.push(code_elem);
            collect_codes(code_elem, chain, outer, ns, &value, out);
            chain.pop();
        }
    }
}

/// `_parse_code_elem`.
fn parse_code(
    elem: Node<'_, '_>,
    chain: &[Node<'_, '_>],
    outer: &[String],
    ns: &Ns,
) -> Option<Code> {
    let (r, lp) = (ns.r.as_str(), ns.lp.as_str());
    let mut value = match elem.get("codeValue").filter(|v| !v.is_empty()) {
        Some(v) => v.to_string(),
        None => elem.get("value").unwrap_or("").to_string(),
    };
    let mut cat_ref_id = String::new();
    for ns_uri in [r, lp] {
        if value.is_empty() {
            if let Some(t) = elem.find(ns_uri, "Value").and_then(|v| v.text()) {
                if !t.is_empty() {
                    value = py_strip(t).to_string();
                }
            }
        }
        if cat_ref_id.is_empty() {
            if let Some(reference) = elem.find(ns_uri, "CategoryReference") {
                if let Some(t) = reference.find(r, "ID").and_then(|c| c.text()) {
                    if !t.is_empty() {
                        cat_ref_id = py_strip(t).to_string();
                    }
                }
            }
        }
    }
    if value.is_empty() {
        return None;
    }
    Some(Code {
        urn: ddi_urn(elem, chain, outer, r, &elem_id(elem, r)),
        label: if cat_ref_id.is_empty() {
            value.clone()
        } else {
            cat_ref_id.clone()
        },
        category_ref: cat_ref_id,
        line: elem.line(),
        value,
        ..Code::default()
    })
}

/// `resolve_code_labels`.
fn resolve_code_labels(
    codelists: &mut [CodeList],
    categories: &HashMap<String, (String, String)>,
    category_texts: &HashMap<String, Texts>,
) {
    for cl in codelists {
        for code in &mut cl.codes {
            let Some((name, label)) = categories.get(&code.category_ref) else {
                continue;
            };
            if !label.is_empty() {
                code.label.clone_from(label);
            }
            code.sdmx_name.clone_from(name);
            if !category_texts.is_empty() {
                code.labels = category_texts
                    .get(&code.category_ref)
                    .cloned()
                    .unwrap_or_default();
            }
        }
    }
}

/// `_parse_concept_elem`.
fn parse_concept(elem: Node<'_, '_>, ns: &Ns, lang: Option<&str>) -> Option<Concept> {
    let r = ns.r.as_str();
    let id = elem_id(elem, r);
    if id.is_empty() {
        return None;
    }
    let name = if ns.cc.is_empty() {
        String::new()
    } else {
        find_text(elem, &ns.cc, "ConceptName", r, None)
    };
    let labels = find_texts(elem, r, "Label", r);
    let descriptions = find_texts(elem, r, "Description", r);
    Some(Concept {
        id,
        name,
        label: pick_text(&labels, lang),
        description: pick_text(&descriptions, lang),
        labels,
        descriptions,
    })
}

// ---------------------------------------------------------------------------
// question.py
// ---------------------------------------------------------------------------

/// `_parse_question_elem`.
fn parse_question(elem: Node<'_, '_>, ns: &Ns, lang: Option<&str>) -> Option<QuestionItem> {
    let id = elem_id(elem, &ns.r);
    if id.is_empty() {
        return None;
    }
    let texts = question_texts(elem, &ns.r, &ns.dc);
    Some(QuestionItem {
        id,
        text: pick_text(&texts, lang),
        texts,
    })
}

/// `_question_texts`.
fn question_texts(elem: Node<'_, '_>, r: &str, dc: &str) -> Texts {
    let mut texts = Texts::new();
    for qt in elem.findall(dc, "QuestionText") {
        let qt_lang = match qt.get("audienceLanguage").filter(|v| !v.is_empty()) {
            Some(v) => v,
            None => qt.get(XML_LANG).unwrap_or(""),
        };
        let mut pieces: Vec<&str> = Vec::new();
        let mut text_lang = "";
        let mut found = Vec::new();
        qt.iter_matching(&[(dc, "Text"), (r, "Text")], &mut found);
        for t in found {
            let Some(text) = t.text().map(py_strip).filter(|s| !s.is_empty()) else {
                continue;
            };
            pieces.push(text);
            if text_lang.is_empty() {
                text_lang = t.get(XML_LANG).unwrap_or("");
            }
        }
        if !pieces.is_empty() {
            let key = if qt_lang.is_empty() {
                text_lang
            } else {
                qt_lang
            };
            texts
                .entry(key.to_string())
                .or_insert_with(|| pieces.join(" "));
        }
    }
    if texts.is_empty() {
        let mut found = Vec::new();
        elem.iter_matching(&[(r, "Text")], &mut found);
        for t in found {
            if let Some(text) = t.text().map(py_strip).filter(|s| !s.is_empty()) {
                texts.insert(t.get(XML_LANG).unwrap_or("").to_string(), text.to_string());
                break;
            }
        }
    }
    texts
}

// ---------------------------------------------------------------------------
// physical.py
// ---------------------------------------------------------------------------

/// `_parse_dr`.
fn parse_dr(elem: Node<'_, '_>, ns: &Ns) -> DataRelationship {
    let (r, lp) = (ns.r.as_str(), ns.lp.as_str());
    let id = elem_id(elem, r);
    let mut seen = HashSet::new();
    let mut refs = Vec::new();
    for (tag_ns, tag) in [(lp, "VariableUsedReference"), (r, "VariableReference")] {
        let mut found = Vec::new();
        elem.descendants(tag_ns, tag, &mut found);
        for vref in found {
            if let Some(t) = vref.find(r, "ID").and_then(|c| c.text()) {
                if t.is_empty() {
                    continue;
                }
                let vid = py_strip(t).to_string();
                if seen.insert(vid.clone()) {
                    refs.push(vid);
                }
            }
        }
    }
    DataRelationship {
        id: if id.is_empty() { "DR".into() } else { id },
        variable_refs: refs,
    }
}

/// `_parse_pi_elem`.
fn parse_pi(elem: Node<'_, '_>, ns: &Ns, lang: Option<&str>) -> PhysicalInstance {
    let (r, pi) = (ns.r.as_str(), ns.pi.as_str());
    let mut id = elem_id(elem, r);
    if id.is_empty() {
        id = "unknown".into();
    }
    let agency = match elem.get("agency").filter(|v| !v.is_empty()) {
        Some(v) => v.to_string(),
        None => elem.findtext(r, "Agency").unwrap_or("").to_string(),
    };
    let mut labels = Texts::new();
    for tag_ns in [r, pi] {
        if let Some(cit) = elem.find(tag_ns, "Citation") {
            labels = find_texts(cit, r, "Title", r);
            if !labels.is_empty() {
                break;
            }
        }
    }
    let label = pick_text(&labels, lang);
    let mut drs = Vec::new();
    let mut all_refs: Vec<String> = Vec::new();
    let mut found = Vec::new();
    elem.descendants(pi, "DataRelationship", &mut found);
    for dr_elem in found {
        let dr = parse_dr(dr_elem, ns);
        all_refs.extend(dr.variable_refs.iter().cloned());
        drs.push(dr);
    }
    let mut seen = HashSet::new();
    let variable_refs = all_refs
        .into_iter()
        .filter(|v| seen.insert(v.clone()))
        .collect();
    let dr_ref_ids = elem
        .findall(r, "DataRelationshipReference")
        .map(|d| elem_id(d, r))
        .filter(|id| !id.is_empty())
        .collect();
    PhysicalInstance {
        label: if label.is_empty() { id.clone() } else { label },
        id,
        agency,
        data_relationships: drs,
        variable_refs,
        dr_ref_ids,
        labels,
    }
}
