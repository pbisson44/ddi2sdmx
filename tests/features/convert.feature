Feature: Convert a study
  As a statistician with survey metadata in DDI
  I want an SDMX structure that a registry can load
  So that the data can be published without retyping its metadata

  Scenario: Convert with the dimensions I choose
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --dimension PROV --dimension GENHLTH --output-sdmx {out}"
    Then the command succeeds
    And the SDMX output is valid
    And the DSD has the dimensions "PROV, GENHLTH"
    And the DSD has the attributes "AGE"

  Scenario: Every coded variable becomes a dimension by default
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --output-sdmx {out}"
    Then the command succeeds
    And the DSD has the dimensions "PROV, GENHLTH"

  Scenario: Validation passes and says so
    Given the bundled Labour Force Survey file
    When I run "convert --physical {input} --validate --output-sdmx {out}"
    Then the command succeeds
    And the SDMX output is valid

  Scenario: A dimension that is not in the file is refused
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --dimension NOPE --output-sdmx {out}"
    Then the command fails with exit code 1
    And the error mentions "NOPE"
