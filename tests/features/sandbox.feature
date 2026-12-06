Feature: Untrusted files
  As an operator who converts files from outside
  I want parsing capped and isolated
  So that a hostile file cannot exhaust or harm the machine

  Scenario: A file too big for the memory cap fails cleanly
    Given a DDI-L file with an 8 MB label
    When I convert it in the sandbox with a memory cap of 1 MB
    Then the conversion fails and names the memory limit
