# 🎬 Project Onboarding

## Overview

Welcome to the travel-assistant backend platform. This guide helps new contributors—engineers, designers, product managers, and documentarians—get oriented with the project’s mission, structure, and workflows.

---

## Quick Start

1. Install prerequisites:  
   - Node.js v16 or later  
   - Docker & Docker Compose  
2. Clone the repo:  
   ```bash
   git clone https://github.com/your-org/travel-assistant.git
   ```
3. See docs/onboarding/developer_onboarding.md for detailed local setup.
4. Run linters and tests:
   ```bash
   npm install  
   npm run lint  
   npm test
   ```
---

## Repository Structure
- `docs/` – Markdown guides, API specs, onboarding docs
- `src/` – Core application code
- `services/` – Microservice implementations
- `tests/` – Unit and integration tests
- `tools/` – Developer utilities and scripts
- `config/` – Configuration templates and environment examples

---

## How to Contribute
- Fork the repo and create a feature branch.
- Follow our commit message convention:
  ```code
  feat(module): brief description
  ```
- Open a pull request against main.
- Tag core maintainers for review.
- Address feedback and squash commits before merging.

---

## Code of Conduct
Please read and adhere to our Code of Conduct in `CODE_OF_CONDUCT.md`. We aim for a welcoming, respectful community.

---

## Communication & Support
- Join the `#backend` channel on Slack for real-time help.
- Use issue labels `help-wanted` or `good-first-issue` to flag tasks you’d like pairing on.
- Review existing issues and PRs before starting new work to avoid duplication.

---

## Release & Versioning
We follow Semantic Versioning.
Releases are tagged on `main` and published automatically via CI.

---

## License
This project is licensed under the MIT License—see LICENSE for details.

---

## Testing & Quality
- Unit tests:
  ```bash 
  npm run test:unit
  ```
- Integration tests:
  ```bash
  npm run test:integration
  ```
- Contract validation:
  ```bash
  npm run test:contracts
  ```
- Linting and formatting are enforced via Husky pre-commit hooks.

---

## CI/CD & Deployment
- CI runs on every PR via GitHub Actions (.github/workflows/ci.yml).
- Artifacts are built and pushed to Docker Hub on merges to main.
- Deployment to staging is automatic; production deploys require a manual “Approve and Deploy” step.
- To trigger a manual deploy:
  ```bash
  ta deploy --env staging
  ```

---

## Monitoring & Observability

---

## Documentation & API Specs

- API schemas live in `docs/api/openapi.yaml`.  
- Browse the interactive Swagger UI at `http://localhost:3000/api/docs`.  
- Service contracts are defined in `config/contracts/`.  
- For data models and JSON schemas, see `config/schemas/`.

---

## Troubleshooting & FAQs

- “Docker Compose fails on port collision”:  
- Run `docker-compose down && docker-compose up`.  
- Inspect `docker ps` to free ports 3000–3003.  
- “Health check returns 503”:  
- Verify each service’s `LOG_LEVEL` isn’t set to `error`.  
- Check service logs:  
  ```bash
  docker-compose logs gateway
  ```  
- “Contract validation errors”:  
- Update your local `selectors.json` or schema files.  
- Run `ta validate` to see detailed diff output.

---

## Glossary

- Gateway:  
The HTTP façade routing requests to downstream microservices.  
- LLM Service:  
Generates natural-language responses for chat.  
- Scraper Service:  
Crawls hotel sites and normalizes search‐result URLs.  
- Verification Service:  
Validates request/response payloads against JSON schemas.  
- Contract:  
A JSON Schema that defines input/output shape for a service.

---

## Additional Resources

- Team Wiki: `https://wiki.your-org.com/travel-assistant`  
- Design docs and architecture diagrams: `docs/architecture/`  
- Previous release notes: `docs/releases/`  
- HashiCorp Vault onboarding: see `docs/security/vault.md`  
- CI/CD pipeline reference: `.github/workflows/ci.yml`