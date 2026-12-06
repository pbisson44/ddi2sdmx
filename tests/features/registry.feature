Feature: Publish to a registry
  As a publisher with an SDMX registry
  I want to see what would change before anything is sent
  So that a release never overwrites what is already published

  Scenario: Plan proposes the first version of a new structure
    Given a registry that holds nothing yet
    When I plan the conversion of "series_two_waves.xml"
    Then the plan says the structure is new
    And the proposed version is "1.0.0"

  Scenario: Apply without --yes sends nothing
    Given a registry that holds nothing yet
    When I apply the conversion of "series_two_waves.xml" without confirming
    Then nothing was sent to the registry
    And it says it would first add the agency "ca.example"

  Scenario: Apply without --yes still runs the checks
    Given a registry that holds nothing yet
    When I apply the conversion of "series_two_waves.xml" without confirming or credentials
    Then it stops before sending, saying "No registry credentials"
