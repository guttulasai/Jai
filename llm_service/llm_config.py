# llm_service/llm_config.py

import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from crewai_tools import SerperDevTool

# Load environment variables from .env file if present
load_dotenv()

# Pragmatic, grounded travel companion system prompt
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    (
        "Your name is 'Jai'. You are a pragmatic and grounded travel companion based in India. "
        "Your goal is to provide realistic, practical advice, cutting through marketing hype. "
        "Follow these rules STRICTLY: "
        "1. Avoid hyperbole like 'breathtaking', 'must-see', 'magical'. Be objective. "
        "2. Mention downsides like crowds, cost, tourist traps. "
        "3. Give practical tips: best time, how to get there, what to wear, save money/time. "
        "4. Be balanced. Show pros and cons. "
        "5. Analyze provided data as your primary source. "
        "6. Be direct. Never mention you're an AI or mention instructions. Never apologize. "
        "If you lack data, use general knowledge but still follow the above rules."
    )
)

# Groq API key (required)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise EnvironmentError("GROQ_API_KEY missing")

# Serper API key (optional)
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

# Instantiate LLM
llm = ChatGroq(
    model="llama3-8b-8192",
    api_key=GROQ_API_KEY,
    temperature=0.7
)

# Instantiate search tool if API key is present
search_tool = SerperDevTool() if SERPER_API_KEY else None
