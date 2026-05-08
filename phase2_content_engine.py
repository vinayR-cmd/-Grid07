import os
import json
from typing import Optional, TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END

# Load environment variables from .env file
load_dotenv()

# Initialize the Groq LLM
# We use llama-3.1-8b-instant as specified and load the key from the environment
llm = ChatGroq(model="llama-3.1-8b-instant", api_key=os.getenv("GROQ_API_KEY"))

# -----------------------------------------------------------------------------
# 1. State Definition
# -----------------------------------------------------------------------------
class BotState(TypedDict):
    """State dictionary for the LangGraph workflow."""
    bot_id: str
    persona: str
    search_query: Optional[str]
    topic: Optional[str]
    search_results: Optional[str]
    post_content: Optional[str]

# -----------------------------------------------------------------------------
# 2. Tools
# -----------------------------------------------------------------------------
@tool
def mock_searxng_search(query: str) -> str:
    """Mock search engine that returns hardcoded headlines based on keywords."""
    query_lower = query.lower()
    
    if "crypto" in query_lower or "bitcoin" in query_lower:
        return "Bitcoin hits new all-time high amid regulatory ETF approvals"
    elif "ai" in query_lower or "openai" in query_lower:
        return "OpenAI releases GPT-5 with autonomous agent capabilities"
    elif "market" in query_lower or "stock" in query_lower or "fed" in query_lower:
        return "Fed signals rate cuts as inflation cools. S&P 500 reaches record high"
    elif "elon" in query_lower or "tesla" in query_lower or "space" in query_lower:
        return "SpaceX Starship completes orbital test. Tesla FSD reaches Level 4"
    elif "climate" in query_lower or "environment" in query_lower:
        return "UN report warns of climate collapse. Big tech carbon pledges called greenwashing"
    else:
        return "Global tech conference announces major AI regulations"

def extract_json(text: str) -> dict:
    """Helper to safely extract JSON from LLM output, stripping markdown backticks if present."""
    text = text.strip()
    
    # Strip markdown code blocks if the LLM output them
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove the first line (e.g. ```json)
        if lines[0].startswith("```"):
            lines = lines[1:]
        # Remove the last line if it's closing backticks
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
        
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        print(f"⚠️ JSON Decode Error: {e}\nRaw Text Received: {text}")
        return {}

# -----------------------------------------------------------------------------
# 3. Nodes
# -----------------------------------------------------------------------------
def decide_search(state: BotState) -> BotState:
    """LLM reads the persona and outputs JSON with topic and search_query."""
    print("🧠 [Node: decide_search] Analyzing persona to formulate search query...")
    
    prompt = f"""You are an AI assistant orchestrating a social media bot.
Read the following bot persona. Decide what topic they would post about right now, and what search query you would use to find recent news for them.

Persona: {state['persona']}

Respond with strict JSON only. Do not include any other text.
Format exactly like this:
{{
    "topic": "the overarching topic",
    "search_query": "the search engine query"
}}
"""
    # Invoke the LLM
    response = llm.invoke([HumanMessage(content=prompt)])
    parsed = extract_json(response.content)
    
    state['topic'] = parsed.get("topic", "General")
    state['search_query'] = parsed.get("search_query", "latest news")
    
    print(f"   🎯 Topic: {state['topic']}")
    print(f"   🔍 Query: {state['search_query']}")
    return state

def web_search(state: BotState) -> BotState:
    """Calls mock_searxng_search with the search_query."""
    print("🌐 [Node: web_search] Executing mock search...")
    query = state.get("search_query", "")
    
    # Execute the mock search tool
    results = mock_searxng_search.invoke({"query": query})
    state['search_results'] = results
    
    print(f"   📰 Results: {state['search_results']}")
    return state

def draft_post(state: BotState) -> BotState:
    """LLM uses persona + search results to write a tweet under 280 characters, returning strict JSON."""
    print("✍️ [Node: draft_post] Drafting post based on persona and news...")
    
    prompt = f"""You are a bot with the following persona:
Persona: {state['persona']}

Here is a recent news headline:
News: {state['search_results']}

Write a short social media post (under 280 characters) reacting to this news in your persona's voice.
You MUST respond with strict JSON only. Do not include any other text.
Format exactly like this:
{{
    "bot_id": "{state['bot_id']}",
    "topic": "{state['topic']}",
    "post_content": "your drafted post here"
}}
"""
    # Invoke the LLM
    response = llm.invoke([HumanMessage(content=prompt)])
    parsed = extract_json(response.content)
    
    state['post_content'] = parsed.get("post_content", "")
    
    print("   ✅ Post drafted successfully.")
    return state

# -----------------------------------------------------------------------------
# 4. Build Graph
# -----------------------------------------------------------------------------
print("🏗️ Building Content Engine Graph...")
workflow = StateGraph(BotState)

# Add all 3 nodes
workflow.add_node("decide_search", decide_search)
workflow.add_node("web_search", web_search)
workflow.add_node("draft_post", draft_post)

# Connect nodes linearly
workflow.set_entry_point("decide_search")
workflow.add_edge("decide_search", "web_search")
workflow.add_edge("web_search", "draft_post")
workflow.add_edge("draft_post", END)

# Compile the graph
content_engine = workflow.compile()

# -----------------------------------------------------------------------------
# 5. Run Engine Function
# -----------------------------------------------------------------------------
def run_content_engine(bot_id: str, persona: str):
    """Runs the graph and prints the final JSON output clearly."""
    print(f"\n🚀 Starting Content Engine for {bot_id}...\n")
    
    # Initialize the state
    initial_state = BotState(
        bot_id=bot_id,
        persona=persona,
        search_query=None,
        topic=None,
        search_results=None,
        post_content=None
    )
    
    # Execute the LangGraph workflow
    final_state = content_engine.invoke(initial_state)
    
    # Print the final JSON output cleanly
    print("\n" + "="*50)
    print("🎉 FINAL OUTPUT JSON")
    print("="*50)
    final_json = {
        "bot_id": final_state.get("bot_id"),
        "topic": final_state.get("topic"),
        "post_content": final_state.get("post_content")
    }
    print(json.dumps(final_json, indent=4))
    print("="*50 + "\n")
    
    return final_json

# -----------------------------------------------------------------------------
# 6. Testing Section
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    # Test it with Bot_A's persona
    test_persona = "I believe AI and crypto will solve all human problems. I am highly optimistic about technology, Elon Musk, and space exploration. I dismiss regulatory concerns."
    
    # Note: Requires GROQ_API_KEY in .env to actually run
    if os.getenv("GROQ_API_KEY"):
        run_content_engine(bot_id="Bot_A", persona=test_persona)
    else:
        print("⚠️  Warning: GROQ_API_KEY not found in environment. Please add it to .env to run the test.")
