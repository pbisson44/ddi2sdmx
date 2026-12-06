Feature: Clear errors
  As a user with a file that cannot be converted
  I want a message that says what is wrong
  So that I can fix it without reading the code

  Scenario: A file that does not exist
    Given a path to a file that does not exist
    When I run "convert --physical {input}"
    Then the command fails with exit code 1
    And the error mentions "not found"

  Scenario: A file that is not XML
    Given a file that is not XML
    When I run "convert --physical {input}"
    Then the command fails with exit code 1
    And the error mentions "valid XML"

  Scenario: A DOCTYPE that declares entities is refused
    Given a DDI-L file with a DOCTYPE
    When I run "convert --physical {input}"
    Then the command fails with exit code 1
    And the error mentions "declares XML entities"

  Scenario: An unknown option is a usage error
    Given the DDI-L file "ddi33_instance.xml"
    When I run "convert --physical {input} --no-such-option"
    Then the command fails with exit code 2
