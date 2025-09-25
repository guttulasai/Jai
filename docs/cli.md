cli.md

# 🖥 travel-assistant CLI

## Installation

  ```bash
  npm install -g travel-assistant
  ```

## Commands

 1. `ta init` 
    Initializes config and environment files.
 2. `ta start`
    Starts all services locally via Docker Compose.
 3. `ta chat --message "<text>"`
    Sends a single chat message to the LLM Service.
    Example:
    ```bash
    ta chat --message "Plan a 3-day trip to Goa"
    ```
 4. `ta suggest --dest "<city>" --from "<YYYY-MM-DD>" --to "<YYYY-MM-DD>"`
    Fetches travel suggestions.
    Example:
    ```bash
    ta suggest --dest "Jaipur" --from "2025-10-10" --to "2025-10-15"
    ```
 5. `ta validate`
    Runs schema validation on all service contracts.

## Global Flags

|  Flag           |  Purpose                    |
|  -------------  |  -----------------------    |
|  `--env <file>` |  Specify a .env file        |
|  `--verbose`    |  Enable detailed logging    |
|  `--help`       |  Show help for any command  |