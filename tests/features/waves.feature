Feature: One wave of a series
  As a survey manager with one DDI file for many quarters
  I want to convert a single wave
  So that each release gets its own structure

  Scenario: Choose a wave by its ID
    Given the DDI-L file "series_two_waves.xml"
    When I run "convert --physical {input} --physical-instance pi-2024 --output-sdmx {out}"
    Then the command succeeds
    And the DSD is named "Survey 2024"

  Scenario: Choose a wave by its title, in any case
    Given the DDI-L file "series_two_waves.xml"
    When I run "convert --physical {input} --physical-instance 'survey 2025' --output-sdmx {out}"
    Then the command succeeds
    And the DSD is named "Survey 2025"

  Scenario: Without a wave, all waves go into one DSD and a warning says so
    Given the DDI-L file "series_two_waves.xml"
    When I run "convert --physical {input} --output-sdmx {out}"
    Then the command succeeds
    And the error mentions "2 waves"
