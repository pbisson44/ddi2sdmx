//! The `ddi2sdmx_core` Python module.

use std::collections::HashMap;

use pyo3::create_exception;
use pyo3::exceptions::PyException;
use pyo3::prelude::*;
use pyo3::types::PyBytes;

use crate::ddi::{parse_lifecycle as parse, Ns};
use crate::xml::ScanError;

create_exception!(
    ddi2sdmx_core,
    Fallback,
    PyException,
    "Read this file with lxml instead."
);
create_exception!(
    ddi2sdmx_core,
    TooManyObjects,
    PyException,
    "Over max_objects."
);

/// Read a DDI-L file; return the document as JSON bytes.
///
/// Raises `Fallback` when lxml should read the file instead (DOCTYPE,
/// another encoding, malformed XML...), and `TooManyObjects` past
/// `max_objects`.
#[pyfunction]
#[pyo3(signature = (data, ns, lang, max_objects))]
fn parse_lifecycle<'py>(
    py: Python<'py>,
    data: &[u8],
    ns: HashMap<String, String>,
    lang: Option<String>,
    max_objects: u64,
) -> PyResult<Bound<'py, PyBytes>> {
    let Some(ns) = Ns::from_map(&ns) else {
        return Err(Fallback::new_err("namespace map lacks r, lp, pi or dc"));
    };
    let json = py.detach(|| {
        parse(data, &ns, lang.as_deref(), max_objects).map(|doc| serde_json::to_vec(&doc))
    });
    match json {
        Ok(Ok(bytes)) => Ok(PyBytes::new(py, &bytes)),
        Ok(Err(e)) => Err(Fallback::new_err(e.to_string())),
        Err(ScanError::Fallback(why)) => Err(Fallback::new_err(why)),
        Err(ScanError::TooManyObjects) => Err(TooManyObjects::new_err(max_objects)),
    }
}

/// The byte ranges of the identified elements of a DDI file:
/// ``(id, start, end)`` in the order the elements end.
///
/// Raises `Fallback` when Python should index the file instead.
#[pyfunction]
fn element_ranges(py: Python<'_>, data: &[u8]) -> PyResult<Vec<(String, u64, u64)>> {
    py.detach(|| crate::ranges::element_ranges(data))
        .map_err(Fallback::new_err)
}

// parse_lifecycle shares no state and releases the GIL while it works,
// so the module is safe without the GIL (free-threaded Python).
#[pymodule(gil_used = false)]
fn ddi2sdmx_core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(parse_lifecycle, m)?)?;
    m.add_function(wrap_pyfunction!(element_ranges, m)?)?;
    m.add("Fallback", m.py().get_type::<Fallback>())?;
    m.add("TooManyObjects", m.py().get_type::<TooManyObjects>())?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
