"""Namespace URIs and identifier maps for DDI-L and SDMX.

All XML namespaces used by ddi2sdmx live here. Import from this
module instead of writing namespace strings by hand anywhere else.

---

URI d'espace de noms et cartes d'identifiants pour DDI-L et SDMX.

Tous les espaces de noms XML utilisés par ddi2sdmx se trouvent ici.
Importez depuis ce module plutôt que d'écrire des chaînes d'espaces
de noms à la main.
"""

__all__: list[str] = []  # internal module: nothing here is public API

# ---------------------------------------------------------------------------
# DDI-L namespace roots, one entry per supported version.
# Each sub-key is a short prefix used throughout the package.
# ---------------------------------------------------------------------------

_DDI_BASE = "ddi:"

#: Namespace maps keyed by DDI-L version string.
#: Sub-keys: ``r`` (reusable), ``lp`` (logical product),
#: ``pi`` (physical instance), ``dc`` (datacollection),
#: ``inst`` (instance).
NS_MAP: dict[str, dict[str, str]] = {
    "3.1": {
        "r": "ddi:reusable:3_1",
        "lp": "ddi:logicalproduct:3_1",
        "pi": "ddi:physicalinstance:3_1",
        "dc": "ddi:datacollection:3_1",
        "inst": "ddi:instance:3_1",
        "g": "ddi:group:3_1",
        "cc": "ddi:conceptualcomponent:3_1",
    },
    "3.2": {
        "r": "ddi:reusable:3_2",
        "lp": "ddi:logicalproduct:3_2",
        "pi": "ddi:physicalinstance:3_2",
        "dc": "ddi:datacollection:3_2",
        "inst": "ddi:instance:3_2",
        "g": "ddi:group:3_2",
        "cc": "ddi:conceptualcomponent:3_2",
    },
    "3.3": {
        "r": "ddi:reusable:3_3",
        "lp": "ddi:logicalproduct:3_3",
        "pi": "ddi:physicalinstance:3_3",
        "dc": "ddi:datacollection:3_3",
        "inst": "ddi:instance:3_3",
        "g": "ddi:group:3_3",
        "cc": "ddi:conceptualcomponent:3_3",
    },
}

#: The set of ``r:`` namespace values that identify DDI-L 3.x files.
DDI_REUSABLE_NS_TO_VERSION: dict[str, str] = {v["r"]: k for k, v in NS_MAP.items()}

# ---------------------------------------------------------------------------
# SDMX 3.0 namespaces
# ---------------------------------------------------------------------------

#: Core SDMX namespaces used when building output XML.
SDMX_NS: dict[str, str] = {
    "mes": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message",
    "str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure",
    "com": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}

#: Schema location used in the SDMX output root element.
SDMX_SCHEMA_LOCATION = (
    "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message "
    "https://registry.sdmx.org/schemas/v3_0/SDMXMessage.xsd"
)

#: SDMX-ML 2.1 namespaces, for the 2.1 writer.
SDMX21_NS: dict[str, str] = {
    "mes": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message",
    "str": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure",
    "com": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}

#: Schema location used in SDMX-ML 2.1 output.
SDMX21_SCHEMA_LOCATION = (
    "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message "
    "https://registry.sdmx.org/schemas/v2_1/SDMXMessage.xsd"
)
