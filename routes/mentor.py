from flask import Blueprint, request, jsonify, render_template, session
from utils.auth import login_required, get_current_student_id
from utils.ai_mentor import get_ai_response, generate_study_plan, generate_skill_explanation, clear_conversation_history
from models.knowledge_tracing import get_student_mastery_profile, get_recommended_skills

mentor_bp = Blueprint("mentor", __name__)


@mentor_bp.route("/mentor")
def mentor_page():
    if "student_id" not in session:
        from flask import redirect, url_for
        return redirect(url_for("auth.login_page"))
    return render_template("mentor.html")


@mentor_bp.route("/api/mentor/chat", methods=["POST"])
@login_required
def chat():
    student_id = get_current_student_id()
    data = request.get_json()
    message = data.get("message", "").strip()
    skill_context = data.get("skill_context")

    if not message:
        return jsonify({"error": "Message cannot be empty"}), 400

    mastery_profile = get_student_mastery_profile(student_id)
    response = get_ai_response(student_id, message, skill_context, mastery_profile)

    return jsonify({"response": response}), 200


@mentor_bp.route("/api/mentor/study-plan", methods=["GET"])
@login_required
def study_plan():
    student_id = get_current_student_id()
    mastery_profile = get_student_mastery_profile(student_id)
    weak_skills = [s for s in mastery_profile if s["status"] in ("at_risk", "learning", "not_started")]

    plan = generate_study_plan(student_id, mastery_profile, weak_skills)
    return jsonify({"study_plan": plan}), 200


@mentor_bp.route("/api/mentor/explain/<int:skill_id>", methods=["GET"])
@login_required
def explain_skill(skill_id):
    student_id = get_current_student_id()

    from database.db import get_db
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT skill_name, difficulty_level FROM skill_nodes WHERE id=?", (skill_id,))
    skill = c.fetchone()
    c.execute("SELECT mastery_score FROM student_mastery WHERE student_id=? AND skill_id=?", (student_id, skill_id))
    mastery_row = c.fetchone()
    conn.close()

    if not skill:
        return jsonify({"error": "Skill not found"}), 404

    mastery = mastery_row["mastery_score"] if mastery_row else 0.0
    explanation = generate_skill_explanation(skill["skill_name"], skill["difficulty_level"], mastery)

    return jsonify({"explanation": explanation, "skill_name": skill["skill_name"]}), 200


@mentor_bp.route("/api/mentor/history", methods=["GET"])
@login_required
def chat_history():
    student_id = get_current_student_id()
    from database.db import get_db
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        SELECT role, message, skill_context, created_at
        FROM ai_conversations WHERE student_id=?
        ORDER BY created_at ASC LIMIT 50
    """, (student_id,))
    history = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify({"history": history}), 200


@mentor_bp.route("/api/mentor/clear", methods=["POST"])
@login_required
def clear_history():
    student_id = get_current_student_id()
    clear_conversation_history(student_id)
    return jsonify({"message": "Conversation cleared"}), 200
