import numpy as np
from sentence_transformers import SentenceTransformer
import chromadb

# Initialize the sentence transformer model
# all-MiniLM-L6-v2 is a fast and efficient embedding model
print("🤖 Loading embedding model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# Initialize ChromaDB as an in-memory vector store
chroma_client = chromadb.Client()

collection = None
bot_personas = {}

def setup_vector_store():
    global collection, bot_personas
    
    # Create a collection to store bot personas
    # We recreate it to ensure a fresh start on each run
    try:
        chroma_client.delete_collection("bot_personas")
    except Exception:
        pass
    collection = chroma_client.create_collection(name="bot_personas")
    
    # Define the 3 bot personas
    bot_personas = {
        "Bot_A": "I believe AI and crypto will solve all human problems. I am highly optimistic about technology, Elon Musk, and space exploration. I dismiss regulatory concerns.",
        "Bot_B": "I believe late-stage capitalism and tech monopolies are destroying society. I am highly critical of AI, social media, and billionaires. I value privacy and nature.",
        "Bot_C": "I strictly care about markets, interest rates, trading algorithms, and making money. I speak in finance jargon and view everything through the lens of ROI."
    }
    
    # Add the bots to the ChromaDB collection
    print("💾 Storing bot personas in ChromaDB...")
    for bot_id, persona_text in bot_personas.items():
        # Generate embedding for the bot persona
        embedding = model.encode(persona_text).tolist()
        
        # Add to ChromaDB collection
        collection.add(
            embeddings=[embedding],
            documents=[persona_text],
            ids=[bot_id]
        )
    print("✅ Bots stored successfully!\n")

def cosine_similarity(vec1, vec2):
    """
    Manually calculates the cosine similarity between two vectors using numpy.
    
    Args:
        vec1 (np.ndarray or list): First vector.
        vec2 (np.ndarray or list): Second vector.
        
    Returns:
        float: Cosine similarity score between -1.0 and 1.0.
    """
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    dot_product = np.dot(v1, v2)
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)
    
    # Avoid division by zero
    if norm_v1 == 0 or norm_v2 == 0:
        return 0.0
        
    return dot_product / (norm_v1 * norm_v2)

def route_post_to_bots(post_content: str, threshold: float = 0.15):
    """
    Embeds a post, queries ChromaDB for the bot personas, calculates 
    cosine similarity manually, and returns bots that match above a threshold.
    
    Args:
        post_content (str): The text content of the incoming post.
        threshold (float): The minimum similarity score to consider a bot a match.
        
    Returns:
        list: A list of bot IDs that exceeded the similarity threshold.
    """
    print(f"📩 Processing New Post: '{post_content}'")
    
    # 1. Embed the incoming post
    post_embedding = model.encode(post_content).tolist()
    
    # 2. Query ChromaDB for all 3 bots
    # We retrieve all 3 bots to calculate similarities manually
    results = collection.get(
        include=["embeddings", "documents"]
    )
    
    bot_ids = results['ids']
    bot_embeddings = results['embeddings']
    
    matched_bots = []
    
    print("🔍 Calculating similarities:")
    # 3. Calculate cosine similarity manually using numpy
    for i in range(len(bot_ids)):
        bot_id = bot_ids[i]
        bot_emb = bot_embeddings[i]
        
        # Manual cosine similarity calculation
        sim_score = cosine_similarity(post_embedding, bot_emb)
        
        # 4. Print each bot's similarity score
        print(f"   🤖 {bot_id} Similarity: {sim_score:.4f}")
        
        # 5. Check if it meets the threshold
        if sim_score >= threshold:
            matched_bots.append((bot_id, sim_score))
            
    print("-" * 40)
    
    # Sort matched bots by similarity score (descending)
    matched_bots.sort(key=lambda x: x[1], reverse=True)
    
    # Extract just the IDs to return
    matched_bot_ids = [bot[0] for bot in matched_bots]
    
    if matched_bot_ids:
        print(f"🎯 Matched Bots (Threshold >= {threshold}): {matched_bot_ids}\n")
    else:
        print(f"🚫 No bots matched (Threshold >= {threshold})\n")
        
    return matched_bot_ids


# -----------------------------------------------------------------------------
# Testing the router
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    setup_vector_store()
    print("🚀 Starting Vector-Based Persona Matching Tests...\n")
    
    post1 = "OpenAI just released a new model that might replace junior developers."
    route_post_to_bots(post1)
    
    post2 = "Bitcoin ETF approved — markets going crazy!"
    route_post_to_bots(post2)
