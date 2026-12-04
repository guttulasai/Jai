"""
Bus crew for Jai: extractor (LLM) -> researcher (LLM + Search Buses tool).
The tool output already includes Python-computed recommendations, so there is
no separate LLM advisor step.
"""
import sys
from datetime import date

from crewai import Agent, Task, Crew, Process, LLM
from bus_tools import SearchBusesTool

llm = LLM(
    model="openai/qwen2.5:7b",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0,
    max_tokens=800,
    timeout=240,
)

search_buses_tool = SearchBusesTool()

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
    role="Bus Research Specialist",
    goal="Find buses between two cities by calling the Search Buses tool.",
    backstory=(
        "You search for buses using the Search Buses tool. "
        "You pass city names and date and get back real bus data from redBus. "
        "You NEVER fabricate bus data. You ALWAYS call the tool."
    ),
    llm=llm,
    tools=[search_buses_tool],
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
        "Call the Search Buses tool with the origin, destination, and date from the extraction.\n\n"
        "RULES:\n"
        "- You MUST call Search Buses exactly once.\n"
        "- Pass from_city, to_city as plain city names (e.g. 'Hyderabad', 'Bangalore').\n"
        "- Pass date in YYYY-MM-DD format."
    ),
    expected_output="Bus search results with recommendations from the Search Buses tool.",
    agent=researcher,
    context=[extract_task],
)

bus_crew = Crew(
    agents=[extractor, researcher],
    tasks=[extract_task, research_task],
    process=Process.sequential,
    verbose=True,
)


def run_bus_crew(query: str) -> str:
    result = bus_crew.kickoff(inputs={"query": query, "today": date.today().isoformat()})
    return str(result)


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "Find buses from Hyderabad to Bangalore on December 10 2026"
    print(f"\n{'=' * 60}\nQuery: {query}\n{'=' * 60}")
    print(run_bus_crew(query))
