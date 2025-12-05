import requests
import json

API_URL = "http://localhost:8000/chat"  # Update if your backend runs elsewhere
QUERIES = [
    "Find study area with aircon",
    "Find a place that I can study and eat",
    "Recommend me vegetarian food",
    "Recommend me halal food",
    "Recommend me food near South Spine",
    "Recommend me study area near South Spine",
    "Recommend me a place for group discussion",
    "Recommend me a place to study until late night",
    "Where can I print documents",
    "I am craving for western food",
    "Find me a place to study with power outlets",
    "Show me food options that open after 9 p.m.",
    "Recommend a place to eat that has air conditioning",
    "Recommend me a quiet place to study",
    "Recommend a place to eat that has air conditioning",
    "Are there any study areas near Lecture Theatre 1A?",
    "Recommend a place to eat that has air conditioning",
    "Show me food options that are open at 1 p.m.",
    "Find vegetarian food open on weekends",
    "Where can I get halal food near the Hive?"
]
OUTPUT_FILE = "chatbot_query_success_results.json"

results = []
success_count = 0

for i, query in enumerate(QUERIES):
    payload = {
        "message": query,
        "conversation_history": [],
        "max_results": 5
    }
    try:
        response = requests.post(API_URL, json=payload)
        if response.status_code == 200:
            llm_response = response.json().get("response", "<no response field>")
            success = True
            success_count += 1
        else:
            llm_response = response.text
            success = False
        results.append({
            "run": i + 1,
            "query": query,
            "status_code": response.status_code,
            "success": success,
            "llm_response": llm_response
        })
        print(f"Run {i+1}: status {response.status_code}, success: {success}")
    except Exception as e:
        results.append({
            "run": i + 1,
            "query": query,
            "status_code": None,
            "success": False,
            "llm_response": str(e)
        })
        print(f"Run {i+1}: ERROR {e}")

success_rate = success_count / len(QUERIES)

summary = {
    "total": len(QUERIES),
    "success": success_count,
    "fail": len(QUERIES) - success_count,
    "success_rate": success_rate
}

with open(OUTPUT_FILE, "w") as f:
    json.dump({"results": results, "summary": summary}, f, indent=2)

print(f"Results written to {OUTPUT_FILE}")
print(f"Success rate: {success_rate:.2%}")
