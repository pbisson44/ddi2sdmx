Feature: Bilingual labels
  As a statistical agency publishing in English and French
  I want every name in the languages the DDI file has
  So that both audiences can read the structure

  Scenario: English and French names come from the DDI file
    Given the DDI-L file "series_two_waves.xml"
    When I run "convert --physical {input} --physical-instance pi-2025 --lang en --lang fr --output-sdmx {out}"
    Then the command succeeds
    And the codelist "SEX" is named "Sex" in English
    And the codelist "SEX" has a French name

  Scenario: A missing translation is never faked
    Given the bundled Labour Force Survey file
    When I run "convert --physical {input} --lang en --lang fr --output-sdmx {out}"
    Then the command succeeds
    And no name taken from the DDI file is in French
    But the names ddi2sdmx gives its own artefacts are in both languages
