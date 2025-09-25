## JSON Schema Definitions
### ChatRequest
  ```json
  {
  "$id": "ChatRequest.json",
  "type": "object",
  "required": ["userId", "message"],
  "properties": {
    "userId":    { "type": "string" },
    "message":   { "type": "string" }
  }
}
```
### ChatResponse
```json
  {
  "$id": "ChatResponse.json",
  "type": "object",
  "required": ["reply", "timestamp"],
  "properties": {
    "reply":     { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" }
  }
}
```
### TravelSuggestion
``` json
{
  "$id": "TravelSuggestion.json",
  "type": "object",
  "required": ["destination", "options"],
  "properties": {
    "destination": { "type": "string" },
    "options":     {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "hotel": { "type": "string" },
          "price": { "type": "number" },
          "rating": { "type": "number" }
        },
        "required": ["hotel", "price"]
      }
    }
  }
}
```

### VerificationResult
``` json
{
  "$id": "VerificationResult.json",
  "type": "object",
  "required": ["ok", "issues"],
  "properties": {
    "ok":     { "type": "boolean" },
    "issues": {
      "type": "array",
      "items": { "type": "string" }
    }
  }
}
```