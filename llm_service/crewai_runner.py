# llm_service/crewai_runner.py

from .llm_config import llm, search_tool

try:
    from modular.llm_service.agents import build_information_agent
except ModuleNotFoundError:
    from llm_service.agents import build_information_agent

def run_crewai_reply(conversation: list[dict]) -> str:
    """
    Run your CrewAI agent non-streaming and return the final message text.
    Replace the placeholder logic with your actual CrewAI Task/Crew execution.
    """
    # Example: join all user messages for now
    user_text = " ".join([m["content"] for m in conversation])
    # TODO: replace with actual CrewAI run
    return f"[CrewAI reply to]: {user_text}"

async def run_crewai_stream(conversation: list[dict]):
    """
    Run your CrewAI agent in streaming mode, yielding tokens.
    Replace the placeholder logic with your actual streaming implementation.
    """
    user_text = " ".join([m["content"] for m in conversation])
    # Example: fake token streaming
    for word in f"[CrewAI streaming reply to]: {user_text}".split():
        yield word
