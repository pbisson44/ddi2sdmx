//! Fast DDI-Lifecycle reader for ddi2sdmx.
//!
//! [`ddi::parse_lifecycle`] reads a DDI-L 3.1/3.2/3.3 file into the same
//! model as the Python reader (`ddi2sdmx.parser.document.parse_document`),
//! as JSON. With the `python` feature it is the `ddi2sdmx_core` extension
//! module.

pub mod ddi;
pub mod ranges;
pub mod xml;

#[cfg(feature = "python")]
mod python;
