import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

# =========================
# GEMINI CLIENT
# =========================
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# =========================
# SAFE JSON PARSER
# =========================
def extract_json(text):
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return None
        return json.loads(text[start:end + 1])
    except:
        return None


# =========================
# CATEGORY VALIDATOR
# =========================
def validate_category(cat):
    valid = [
        "pothole", "road_damage", "garbage", "water_leakage",
        "drainage_blockage", "streetlight_fault", "electricity_issue",
        "encroachment", "illegal_dumping", "air_pollution",
        "sewage_overflow", "broken_road", "water_contamination",
        "noise_pollution", "traffic_signal_issue", "fallen_tree",
        "construction_hazard", "public_property_damage"
    ]
    return cat if cat in valid else "public_property_damage"


# =========================
# IMAGE + TEXT ANALYSIS (IMPROVED PROMPT)
# =========================
def analyze_civic_image_with_ai(image, text=""):

    prompt = f"""
SYSTEM:
You are a SENIOR CIVIC INFRASTRUCTURE DAMAGE ANALYST working for a government disaster-response AI.

You do NOT summarize text.
You ANALYZE infrastructure failure like a civil engineer + safety inspector.

--------------------------------
INPUT
--------------------------------
TEXT: {text}

--------------------------------
CRITICAL INSTRUCTIONS
--------------------------------
- You MUST inspect image carefully (visual evidence is primary)
- Text is secondary support only
- NEVER copy input text into summary
- NEVER say "unable to analyze"

--------------------------------
DECISION PROCESS (INTERNAL)
--------------------------------
1. Identify infrastructure type (road, drainage, electricity, waste, etc.)
2. Detect physical failure
3. Map to EXACT civic category
4. Estimate severity based on danger to humans
5. Predict consequences if ignored
6. Propose prevention / fix strategy

--------------------------------
CATEGORIES (STRICT)
--------------------------------
pothole, road_damage, garbage, water_leakage,
drainage_blockage, streetlight_fault, electricity_issue,
encroachment, illegal_dumping, air_pollution,
sewage_overflow, broken_road, water_contamination,
noise_pollution, traffic_signal_issue, fallen_tree,
construction_hazard, public_property_damage

RULE:
ONLY use "public_property_damage" if truly impossible to classify.

--------------------------------
SEVERITY GUIDE
--------------------------------
low → minor inconvenience
medium → needs repair
high → safety risk
critical → immediate danger

--------------------------------
AI SUMMARY RULES (VERY IMPORTANT)
--------------------------------
- 5 to 8 sentences
- MUST NOT repeat input
- MUST explain:
  • What is broken
  • Why it is dangerous
  • Who is affected (citizens/society)
  • What happens if ignored
  • How to fix / prevent

--------------------------------
OUTPUT JSON ONLY
--------------------------------
{{
  "category": "",
  "severity": "",
  "department": "",
  "ai_summary": "",
  "priority_score": 0
}}
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[prompt, image]
        )

        data = extract_json(response.text)

        if data:
            data["category"] = validate_category(data.get("category"))

            # force department fallback if missing
            if not data.get("department"):
                data["department"] = "municipality"

            return data

    except Exception:
        pass

    # ⚠️ No weak “analysis fallback” anymore
    return {
        "category": "public_property_damage",
        "severity": "medium",
        "department": "municipality",
        "ai_summary": "Infrastructure issue detected but AI confidence is low. Requires manual inspection for classification, risk evaluation, and repair planning.",
        "priority_score": 50
    }


# =========================
# TEXT ONLY ANALYSIS (IMPROVED PROMPT)
# =========================
def analyze_issue_with_ai(text=""):

    prompt = f"""
SYSTEM:
You are a SENIOR CIVIC INFRASTRUCTURE ANALYST.

You analyze civic complaints like a government engineering + safety expert.

--------------------------------
INPUT
--------------------------------
TEXT: {text}

--------------------------------
INSTRUCTIONS
--------------------------------
- Do NOT repeat input text
- Do NOT summarize
- Think like a civil engineer diagnosing a real failure

--------------------------------
TASK
--------------------------------
1. Identify infrastructure problem
2. Map to correct civic category
3. Evaluate severity
4. Predict real-world risk
5. Suggest prevention measures

--------------------------------
CATEGORIES (STRICT)
--------------------------------
pothole, road_damage, garbage, water_leakage,
drainage_blockage, streetlight_fault, electricity_issue,
encroachment, illegal_dumping, air_pollution,
sewage_overflow, broken_road, water_contamination,
noise_pollution, traffic_signal_issue, fallen_tree,
construction_hazard, public_property_damage

--------------------------------
AI SUMMARY RULES
--------------------------------
- 5–8 sentences
- MUST include:
  • civic impact
  • safety risk
  • societal impact
  • prevention steps
- MUST NOT copy input text

--------------------------------
OUTPUT JSON ONLY
--------------------------------
{{
  "category": "",
  "severity": "",
  "department": "",
  "ai_summary": "",
  "priority_score": 0
}}
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        data = extract_json(response.text)

        if data:
            data["category"] = validate_category(data.get("category"))

            if not data.get("department"):
                data["department"] = "municipality"

            return data

    except Exception:
        pass

    return {
        "category": "public_property_damage",
        "severity": "medium",
        "department": "municipality",
        "ai_summary": "Civic issue detected but analysis confidence is low. Manual review required for proper assessment.",
        "priority_score": 50
    }


# =========================
# DUPLICATE DETECTION (IMPROVED)
# =========================
def check_duplicate_issue(new_issue, existing_issues):

    issue_text = f"{new_issue.title} {new_issue.description}"

    prompt = f"""
SYSTEM:
You are a GOVERNMENT CIVIC DUPLICATE DETECTION ENGINE.

--------------------------------
GOAL
--------------------------------
Detect duplicate civic complaints using meaning, not wording.

--------------------------------
RULES
--------------------------------
- Same infrastructure issue → duplicate
- Same location + same damage → duplicate
- Previously resolved issue reported again → duplicate
- Ignore wording differences completely
- Focus on semantic meaning + real-world similarity

--------------------------------
NEW ISSUE
--------------------------------
{issue_text}

--------------------------------
EXISTING ISSUES
--------------------------------
"""

    for i in existing_issues:
        prompt += f"""
ID: {i.id}
STATUS: {i.status}
TEXT: {i.title} {i.description}
"""

    prompt += """
--------------------------------
OUTPUT JSON ONLY
--------------------------------
{
  "is_duplicate": true/false,
  "duplicate_issue_id": null,
  "reason": ""
}

REASON MUST INCLUDE:
- similarity explanation
- infrastructure match
- status relevance (resolved/active)
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        data = extract_json(response.text)

        if data:
            if data.get("is_duplicate") and not data.get("duplicate_issue_id"):
                data["is_duplicate"] = False
                data["reason"] = "Missing duplicate ID returned by model"

            return data

    except Exception:
        pass

    return {
        "is_duplicate": False,
        "duplicate_issue_id": None,
        "reason": ""
    }