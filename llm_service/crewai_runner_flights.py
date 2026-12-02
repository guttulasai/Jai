"""
Flight crew for Jai: extractor (LLM) -> researcher (LLM + Search Flights tool).
Airport lookup, picks and booking links are done in code inside the tool,
so there is no separate LLM advisor step.
"""
import sys
from datetime import date, timedelta

from crewai import Agent, Task, Crew, Process, LLM
from ignav_tools import SearchFlightsTool

llm = LLM(
    model="openai/qwen2.5:7b",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0,
    max_tokens=800,
    timeout=240,
)

search_flights_tool = SearchFlightsTool()


def calendar(days: int = 21) -> str:
    """Next few weeks with weekdays, so the model looks dates up instead of computing them."""
    today = date.today()
    rows = []
    for i in range(days):
        d = today + timedelta(days=i)
        note = " (today)" if i == 0 else " (tomorrow)" if i == 1 else ""
        rows.append(f"{d:%a} {d.isoformat()}{note}")
    return "\n".join(rows)


extractor = Agent(
    role="Travel Request Extractor",
    goal="Extract the trip details from the user's message.",
    backstory=(
        "You parse Indian travel requests. You output only the requested fields. "
        "You never compute dates yourself; you look them up in the calendar you are given."
    ),
    llm=llm,
    verbose=True,
    allow_delegation=False,
)

researcher = Agent(
    role="Flight Research Specialist",
    goal="Find flights by calling the Search Flights tool once.",
    backstory=(
        "You search flights using the Search Flights tool and never fabricate flight data, "
        "prices or links. You ALWAYS call the tool."
    ),
    llm=llm,
    tools=[search_flights_tool],
    verbose=True,
    allow_delegation=False,
    max_iter=5,
)

extract_task = Task(
    description=(
        "Calendar (use it to turn words like 'this Saturday' or 'tomorrow' into a date):\n"
        "{calendar}\n\n"
        "'This <weekday>' means the first matching day in the calendar after today. "
        "'Next <weekday>' means the one a week after that.\n\n"
        "User message: {query}\n\n"
        "Output exactly these lines:\n"
        "Origin: <city>\n"
        "Destination: <city>\n"
        "Date: YYYY-MM-DD\n"
        "Return date: YYYY-MM-DD or none\n"
        "Budget INR: <number or 0>\n"
        "Adults: <number, default 1>"
    ),
    expected_output="Six lines: Origin, Destination, Date, Return date, Budget INR, Adults.",
    agent=extractor,
)

research_task = Task(
    description=(
        "Call the Search Flights tool once with the details from the extraction.\n"
        "- Pass from_city and to_city as plain city names.\n"
        "- Pass date (and return_date only if it is not 'none') as YYYY-MM-DD.\n"
        "- Pass budget_inr and adults as numbers."
    ),
    expected_output="Flight results with recommendations and booking links from the Search Flights tool.",
    agent=researcher,
    context=[extract_task],
)

flight_crew = Crew(
    agents=[extractor, researcher],
    tasks=[extract_task, research_task],
    process=Process.sequential,
    verbose=True,
)


def run_flight_crew(query: str) -> str:
    result = flight_crew.kickoff(inputs={"query": query, "calendar": calendar()})
    return str(result)


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else \
        "I want to fly from Visakhapatnam to Goa this Saturday. My budget is ₹6,000."
    print(f"\n{'=' * 60}\nQuery: {query}\n{'=' * 60}")
    print(run_flight_crew(query))
