Feature: Reproducible output
  As a team that keeps its outputs under version control
  I want the same input to give the same bytes
  So that a diff shows only real changes

  Scenario: Two runs with the same time give identical files
    Given the DDI-L file "series_two_waves.xml"
    When I run "convert --physical {input} --physical-instance pi-2025 --prepared 2026-01-01T00:00:00Z --output-sdmx {out}"
    And I run the same command again into a second file
    Then both files are identical
