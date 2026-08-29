from flask import Flask, render_template, request, jsonify
from pathlib import Path
from datetime import datetime
import json

BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
    static_url_path="/static"
)

RULES_FILE = BASE_DIR / "data" / "waste_rules.json"
FEEDBACK_FILE = BASE_DIR / "data" / "feedback.jsonl"

with RULES_FILE.open("r", encoding="utf-8") as f:
    RULES = json.load(f)

KEYWORDS = {
    "WET_ORGANIC": ["banana","peel","food","fruit","vegetable","leftover","leaf","leaves","garden"],
    "DRY_RECYCLABLE": ["bottle","plastic bottle","paper","cardboard","newspaper","tin","can","metal","glass","box","notebook"],
    "HAZARDOUS_OR_EWASTE": ["battery","mobile","phone","laptop","computer","charger","cable","electronic","electronics","bulb","tv"],
}

LABELS = {
    "WET_ORGANIC":"Wet / Organic",
    "DRY_RECYCLABLE":"Dry / Recyclable",
    "HAZARDOUS_OR_EWASTE":"Hazardous / E-Waste",
    "OTHER_OR_UNCERTAIN":"Other / Uncertain"
}

def classify(text):
    q = text.lower()
    scores = {c: 0 for c in KEYWORDS}
    for c, words in KEYWORDS.items():
        scores[c] = sum(1 for w in words if w in q)
    category = max(scores, key=scores.get)
    if scores[category] == 0:
        return "OTHER_OR_UNCERTAIN","Low","The item could not be confidently identified from the description.","Check local waste guidance before disposal."
    confidence = "High" if scores[category] >= 2 else "Medium"
    if category == "WET_ORGANIC":
        action = "Use the wet/organic stream, subject to local rules."
    elif category == "DRY_RECYCLABLE":
        action = "Use the dry/recycling stream if accepted locally."
    else:
        action = "Do not place it in ordinary household waste; use an authorized special/e-waste route."
    return category, confidence, f"The description contains cues associated with {LABELS[category].lower()}.", action

def rag_retrieve(text):
    q = text.lower()
    best = None
    score = 0
    for row in RULES:
        s = sum(1 for keyword in row["keywords"] if keyword in q)
        if s > score:
            score, best = s, row
    return best or {
        "title":"No matching local rule",
        "instruction":"Check your municipal waste policy for the correct disposal route.",
        "source":"EcoSort AI demo knowledge base"
    }

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/analyze")
def analyze():
    text = request.form.get("text","").strip()
    image = request.files.get("image")
    combined = f"{text} {image.filename if image else ''}".strip()
    if not combined:
        return jsonify(ok=False, error="Enter a description or upload an image."), 400
    category, confidence, reason, action = classify(combined)
    return jsonify(ok=True, category=category, category_label=LABELS[category],
                   confidence=confidence, reason=reason, action=action,
                   local_rule=rag_retrieve(combined))

@app.post("/api/feedback")
def feedback():
    payload = request.get_json(silent=True) or {}
    with FEEDBACK_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "feedback": payload.get("feedback"),
            "category": payload.get("category")
        }) + "\n")
    return jsonify(ok=True, message="Feedback saved locally.")

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
