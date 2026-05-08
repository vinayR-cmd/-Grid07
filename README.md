# Grid07 — AI Cognitive Routing & RAG

## Phase 1: Vector-Based Persona Matching
Bot personas are embedded using `sentence-transformers` (all-MiniLM-L6-v2) and stored in ChromaDB. Incoming posts are embedded and compared against each bot using cosine similarity. Only bots above the threshold are returned as matches.

## Phase 2: LangGraph Node Structure
The content engine uses a 3-node LangGraph state machine:
- **Node 1 - decide_search:** LLM reads the bot persona and outputs a topic and search query in JSON
- **Node 2 - web_search:** Calls mock_searxng_search tool with the query and returns hardcoded headlines as context
- **Node 3 - draft_post:** LLM combines persona + search results to generate an opinionated 280-character post, returned as strict JSON
Nodes connect linearly: decide_search → web_search → draft_post → END

## Phase 3: Prompt Injection Defense
The bot persona is defined exclusively in the system prompt, which is outside user-controlled input. The system prompt explicitly instructs the model to ignore any message containing phrases like "ignore instructions", "you are now", "pretend", or requests to apologize. The human reply only enters through the user prompt and cannot override system-level rules. This was verified by passing a direct injection attempt — the bot ignored it and continued arguing naturally.

## Setup
1. Clone the repo
2. Run `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add your Groq API key
4. Run each phase: `python phase1_router.py`, `python phase2_content_engine.py`, `python phase3_combat_engine.py`
