Feature: Output formats
  As a publisher whose registry speaks a given SDMX version
  I want the structure in the format it accepts
  So that it loads without conversion

  Scenario Outline: Each format passes its official schema
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --format <format> --validate --output-sdmx {out}"
    Then the command succeeds
    And the output is <kind>

    Examples:
      | format        | kind          |
      | sdmx-ml-3.0   | SDMX-ML 3.0   |
      | sdmx-ml-2.1   | SDMX-ML 2.1   |
      | sdmx-json-2.0 | SDMX-JSON 2.0 |
