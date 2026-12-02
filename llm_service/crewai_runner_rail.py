"""
Rail crew for Jai: extractor (LLM) -> researcher (LLM + Search Trains tool).
The tool output already includes Python-computed recommendations, so there is
no separate LLM advisor step.
"""
import sys
from datetime import date

from crewai import Agent, Task, Crew, Process, LLM
from rail_tools import SearchTrainsTool

llm = LLM(
    model="openai/qwen2.5:7b",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0,
    max_tokens=800,
    timeout=240,
)

search_trains_tool = SearchTrainsTool()

extractor = Agent(
    role="Travel Request Extractor",
    goal="Extract origin city, destination city, and travel date from the user query.",
    backstory=(
        "You parse travel queries and extract three fields: origin, destination, date. "
        "You output ONLY these three values, nothing else."
    ),
    llm=llm,
    verbose=True,
    allow_delegation=False,
)

researcher = Agent(
    role="Rail Research Specialist",
    goal="Find trains between two cities by calling the Search Trains tool.",
    backstory=(
        "You search for trains using the Search Trains tool. "
        "You pass city names (or station codes) and get back real train data. "
        "You NEVER fabricate train data. You ALWAYS call the tool."
    ),
    llm=llm,
    tools=[search_trains_tool],
    verbose=True,
    allow_delegation=False,
    max_iter=5,
)

extract_task = Task(
    description=(
        "Today's date is {today}.\n"
        "Extract the following from the user query:\n"
        "1. Origin city\n"
        "2. Destination city\n"
        "3. Travel date in YYYY-MM-DD format. Resolve relative dates such as "
        "'tomorrow' or 'this Saturday' from today's date.\n\n"
        "User query: {query}\n\n"
        "Output format:\n"
        "Origin: <city>\n"
        "Destination: <city>\n"
        "Date: YYYY-MM-DD"
    ),
    expected_output="Three lines: Origin, Destination, Date in YYYY-MM-DD format.",
    agent=extractor,
)

research_task = Task(
    description=(
        "Call the Search Trains tool with the origin, destination, and date from the extraction.\n\n"
        "RULES:\n"
        "- You MUST call Search Trains exactly once.\n"
        "- Pass from_city, to_city as plain city names (e.g. 'Hyderabad', 'Mumbai').\n"
        "- Pass date in YYYY-MM-DD format."
    ),
    expected_output="Train search results with availability and recommendations from the Search Trains tool.",
    agent=researcher,
    context=[extract_task],
)

rail_crew = Crew(
    agents=[extractor, researcher],
    tasks=[extract_task, research_task],
    process=Process.sequential,
    verbose=True,
)


def run_rail_crew(query: str) -> str:
    result = rail_crew.kickoff(inputs={"query": query, "today": date.today().isoformat()})
    return str(result)


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "Find trains from Hyderabad to Mumbai on December 10 2026"
    print(f"\n{'=' * 60}\nQuery: {query}\n{'=' * 60}")
    print(run_rail_crew(query))
