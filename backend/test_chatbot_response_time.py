
import requests
import time
import statistics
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
    "Show me food options that open after 9 p.m.",
    "Find vegetarian food open on weekends",
    "Where can I get halal food near the Hive?"
]
OUTPUT_FILE = "chatbot_response_times.json"

results = []

for i, query in enumerate(QUERIES):
    payload = {
        "message": query,
        "conversation_history": [],
        "max_results": 5
    }
    start = time.time()
    try:
        response = requests.post(API_URL, json=payload)
        elapsed = time.time() - start
        results.append({
            "run": i + 1,
            "query": query,
            "status_code": response.status_code,
            "elapsed": elapsed,
            "response": response.json() if response.status_code == 200 else response.text
        })
        print(f"Run {i+1}: {elapsed:.3f}s, status {response.status_code}")
    except Exception as e:
        elapsed = time.time() - start
        results.append({
            "run": i + 1,
            "query": query,
            "status_code": None,
            "elapsed": elapsed,
            "response": str(e)
        })
        print(f"Run {i+1}: ERROR {e}")

# Calculate stats
elapsed_times = [r["elapsed"] for r in results if r["status_code"] == 200]
if elapsed_times:
    mean = statistics.mean(elapsed_times)
    median = statistics.median(elapsed_times)
    stdev = statistics.stdev(elapsed_times) if len(elapsed_times) > 1 else 0.0
else:
    mean = median = stdev = 0.0

stats = {
    "mean": mean,
    "median": median,
    "stdev": stdev,
    "n_success": len(elapsed_times),
    "n_total": len(QUERIES)
}

print("\nStats:", stats)

with open(OUTPUT_FILE, "w") as f:
    json.dump({"results": results, "stats": stats}, f, indent=2)

print(f"Results written to {OUTPUT_FILE}")
