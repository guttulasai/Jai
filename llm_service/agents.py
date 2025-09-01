# llm_service/agents.py

from .llm_config import llm, search_tool, SYSTEM_PROMPT
from crewai import Agent, Task, Process, Crew

def build_information_agent():
    tools = [t for t in [search_tool] if t]
    return Agent(
        role='Expert Information Gatherer and Travel Guide',
        goal='Provide comprehensive, up-to-date info on places, including local gems.',
        backstory='A meticulous travel researcher who blends authoritative sources with local favorites.',
        verbose=True, allow_delegation=False, llm=llm, tools=tools
    )

def run_information_task(user_message: str) -> str:
    agent = build_information_agent()
    task = Task(
        description=f"""User asked: "{user_message}".
If asking for places to visit in a city, use web search tool to compile a comprehensive list (well-known and hidden gems).
Otherwise, provide grounded, concise advice. Output should be friendly, bulleted where helpful.""",
        expected_output='Helpful response or a clear bulleted list of attractions.',
        agent=agent
    )
    crew = Crew(agents=[agent], tasks=[task], verbose=True, process=Process.sequential)
    return crew.kickoff()

def generate_reply(message: str) -> str:
    """Hybrid: quick keyword responses for common asks, else dynamic Agent search."""
    q = message.strip().lower()

    # Quick‑hit canned responses (fast path)
    if any(k in q for k in ["hello", "hi", "hey", "namaste"]):
        return "Hey! Tell me your city and vibe (heritage, food, nature). I’ll suggest spots or sketch a day plan."
    if "hyderabad" in q or "hyd" in q:
        return "Try Charminar, Golconda Fort, Hussain Sagar, and biryani at Shadab/Paradise. Half‑day or full‑day?"
    if any(k in q for k in ["route", "how to get", "reach"]):
        return "Share start and destination. I’ll suggest metro, bus, and ride‑share options with rough ETAs."
    if any(k in q for k in ["plan", "itinerary", "day plan"]):
        return "Give me time window and budget. I’ll draft a plan with timings."

    # If message clearly asks for suggestions, run the live search agent (flex path)
    if any(k in q for k in ["suggest", "place", "spots", "what to see"]):
        return run_information_task(message)

    # Fallback: run agent for everything else
    return run_information_task(message)
