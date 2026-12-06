Feature: Config files
  As someone who converts the same survey every quarter
  I want my choices saved in a file
  So that every run is the same

  Scenario: Convert from a config file written by inspect
    Given the DDI-L file "ddi33_instance.xml"
    When I run "inspect {input} --write-config {config}"
    And I run "convert --config {config} --output-sdmx {out}"
    Then the command succeeds
    And the SDMX output is valid

  Scenario: An unknown key is refused
    Given a config file with the key "dimensoins"
    When I run "convert --config {config}"
    Then the command fails with exit code 1
    And the error mentions "dimensoins"
