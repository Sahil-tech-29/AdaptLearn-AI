"""
AI Mentor powered by Groq (llama3-70b-8192).
Provides personalized explanations, study plans, and adaptive guidance
based on the student's current knowledge state.
"""

import os
from groq import Groq
from database.db import get_db

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"
MAX_HISTORY = 10  # messages to retain in context


def get_ai_response(student_id: int, user_message: str, skill_context: str = None, mastery_profile: list = None) -> str:
    """
    Get personalized AI mentor response for a student.
    Includes conversation history + mastery context.
    """
    conn = get_db()
    c = conn.cursor()

    # Fetch recent conversation history
    c.execute("""
        SELECT role, message FROM ai_conversations
        WHERE student_id=?
        ORDER BY created_at DESC LIMIT ?
    """, (student_id, MAX_HISTORY))
    history_rows = c.fetchall()
    conn.close()

    history = [{"role": r["role"], "content": r["message"]} for r in reversed(history_rows)]

    # Build system prompt with student context
    system_prompt = _build_system_prompt(skill_context, mastery_profile)

    messages = [{"role": "system", "content": system_prompt}] + history + [{"role": "user", "content": user_message}]

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=800,
            temperature=0.7
        )
        reply = response.choices[0].message.content

        # Save conversation
        _save_message(student_id, "user", user_message, skill_context)
        _save_message(student_id, "assistant", reply, skill_context)

        return reply

    except Exception as e:
        return f"I'm having trouble connecting right now. Please try again in a moment. (Error: {str(e)})"


def generate_study_plan(student_id: int, mastery_profile: list, weak_skills: list) -> str:
    """Generate a personalized weekly study plan based on mastery profile."""
    weak_summary = ", ".join([s["skill_name"] for s in weak_skills[:5]]) if weak_skills else "none identified"
    mastered = [s["skill_name"] for s in mastery_profile if s["status"] == "mastered"]
    mastered_summary = ", ".join(mastered[:5]) if mastered else "none yet"

    prompt = f"""
    Based on this student's learning profile, create a focused 7-day study plan:

    Mastered Skills: {mastered_summary}
    Skills Needing Attention: {weak_summary}
    Total Skills in Curriculum: {len(mastery_profile)}

    Create a practical day-by-day plan with:
    - Specific topics for each day
    - Estimated time per session (30-60 mins)
    - Mix of review and new learning
    - Encouraging and motivating tone

    Format it clearly with Day 1, Day 2... headings.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are an expert Data Science tutor creating personalized study plans. Be specific, practical, and encouraging."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.6
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Could not generate study plan. Error: {str(e)}"


def generate_skill_explanation(skill_name: str, difficulty_level: int, student_mastery: float) -> str:
    """Generate a tailored explanation of a skill based on student's current level."""
    level_desc = ["beginner", "beginner", "intermediate", "advanced", "expert"][min(difficulty_level, 4)]
    mastery_desc = "just starting" if student_mastery < 0.3 else "building understanding" if student_mastery < 0.6 else "nearly proficient"

    prompt = f"""
    Explain '{skill_name}' to a Data Science student who is {mastery_desc} (mastery: {round(student_mastery*100)}%).
    This is a {level_desc}-level topic.

    Structure your explanation with:
    1. A simple one-line definition
    2. Why it matters in Data Science (real-world use)
    3. Key concept breakdown (3-4 bullet points)
    4. A simple code example if applicable
    5. One practical tip to remember it

    Keep it clear, concise, and motivating.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are an expert Data Science educator. Explain concepts clearly with practical examples."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=700,
            temperature=0.5
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Could not generate explanation. Error: {str(e)}"


def _build_system_prompt(skill_context: str = None, mastery_profile: list = None) -> str:
    base = """You are an expert AI Mentor for a Data Science adaptive learning platform.
Your role is to:
- Guide students through Data Science concepts with clarity and encouragement
- Adapt explanations to the student's knowledge level
- Provide practical examples, code snippets, and real-world applications
- Motivate students who are struggling and challenge those who are excelling
- Answer questions about Python, Statistics, ML, Deep Learning, and Data Engineering
- Keep responses focused, practical, and under 300 words unless a detailed explanation is needed

Always be encouraging, patient, and use simple analogies for complex topics."""

    if skill_context:
        base += f"\n\nCurrent Topic Context: The student is studying '{skill_context}'."

    if mastery_profile:
        weak = [s["skill_name"] for s in mastery_profile if s["status"] in ("at_risk", "learning")][:3]
        strong = [s["skill_name"] for s in mastery_profile if s["status"] == "mastered"][:3]
        if weak:
            base += f"\n\nStudent's weak areas: {', '.join(weak)}. Be extra supportive on these topics."
        if strong:
            base += f"\n\nStudent's strong areas: {', '.join(strong)}. Build on these strengths."

    return base


def _save_message(student_id: int, role: str, message: str, skill_context: str = None):
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        INSERT INTO ai_conversations (student_id, role, message, skill_context)
        VALUES (?,?,?,?)
    """, (student_id, role, message, skill_context))
    conn.commit()
    conn.close()


def clear_conversation_history(student_id: int):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM ai_conversations WHERE student_id=?", (student_id,))
    conn.commit()
    conn.close()
