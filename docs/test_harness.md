# Running Tests
  - Unit tests
      ```bash
          npm run test:unit
       ```
    
  - Integration tests
      ```bash
          npm run test:integration
       ```
  - Contract validation
      ```bash
          ta validate
      ```
---
# Test Structure
  - `tests/unit`
   Service-level logic tests
  - `tests/integration` 
  End-to-end route flows
  - `schemas/`
   JSON schemas used for contract tests