Feature: Provenance
  As an auditor
  I want to know where every SDMX element came from
  So that each one can be traced to the DDI item, file and line

  Scenario: Every code is derived from a DDI item
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --output-sdmx {out} --output-prov {prov}"
    Then the command succeeds
    And every SDMX code in the provenance is derived from a DDI item
    And the provenance names the file "ddi33_instance.xml"
