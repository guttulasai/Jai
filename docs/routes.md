## API Routes
|  Method  |  Path            |  Service                |  Description                                      |
| -------- | ------           |  -------                |  -----------                                      |
|  POST	   |   /chat          |  Gateway → LLM          | Sends user message to LLM Service for response    |
|  POST	   |  /chat/stream	  |  Gateway → LLM          | Opens streaming chat response from LLM Service    |
|  GET	   |  /travel/suggest |  Gateway → Scraper      | Requests travel suggestions from Scraper Service  |
|  POST	   |  /suggest        |  Scraper                | Internal endpoint to collect across scrapers      |
|  POST	   |  /verify         |  Scraper → Verification	| Validates scraped suggestions                     |
|  POST    |  /verify         |  Gateway → Verification	| Validates merged travel suggestions               |


## Request & Response Shapes
 - **ChatRequest**
  - userId (string)
  - message (string)

 - **ChatResponse**
   - reply (string)
   - timestamp (string) ISO8601

 - **SuggestionRequest**
   - destination (string)
   - dates (object)
     - from (string)
     - to (string)

 - **VerificationResult**
   - ok (boolean)
   - issues (array of strings)