from flask import Blueprint, request, jsonify, render_template, session
from utils.auth import login_required, get_current_student_id
from models.knowledge_tracing import update_mastery, get_recommended_skills
from database.db import get_db

learning_bp = Blueprint("learning", __name__)


@learning_bp.route("/learn")
def learn_page():
    if "student_id" not in session:
        from flask import redirect, url_for
        return redirect(url_for("auth.login_page"))
    return render_template("learn.html")


@learning_bp.route("/quiz")
def quiz_page():
    if "student_id" not in session:
        from flask import redirect, url_for
        return redirect(url_for("auth.login_page"))
    return render_template("quiz.html")


@learning_bp.route("/api/skills", methods=["GET"])
@login_required
def get_skills():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        SELECT id, skill_name, topic, difficulty_level, prerequisite_id
        FROM skill_nodes ORDER BY topic, difficulty_level
    """)
    skills = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify({"skills": skills}), 200


@learning_bp.route("/api/skills/<int:skill_id>", methods=["GET"])
@login_required
def get_skill_detail(skill_id):
    student_id = get_current_student_id()
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT sn.*, COALESCE(sm.mastery_score, 0.0) as mastery_score,
               COALESCE(sm.attempts, 0) as attempts,
               COALESCE(sm.correct, 0) as correct
        FROM skill_nodes sn
        LEFT JOIN student_mastery sm ON sn.id=sm.skill_id AND sm.student_id=?
        WHERE sn.id=?
    """, (student_id, skill_id))
    skill = c.fetchone()

    c.execute("""
        SELECT COUNT(*) as question_count FROM quiz_questions WHERE skill_id=?
    """, (skill_id,))
    q_count = c.fetchone()["question_count"]

    conn.close()

    if not skill:
        return jsonify({"error": "Skill not found"}), 404

    s = dict(skill)
    s["mastery_percent"] = round(s["mastery_score"] * 100, 1)
    s["question_count"] = q_count

    return jsonify({"skill": s}), 200


@learning_bp.route("/api/quiz/questions/<int:skill_id>", methods=["GET"])
@login_required
def get_quiz_questions(skill_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        SELECT id, question, option_a, option_b, option_c, option_d
        FROM quiz_questions WHERE skill_id=?
        ORDER BY RANDOM() LIMIT 5
    """, (skill_id,))
    questions = [dict(r) for r in c.fetchall()]
    conn.close()

    if not questions:
        return jsonify({"error": "No questions available for this skill yet"}), 404

    return jsonify({"questions": questions, "skill_id": skill_id}), 200


@learning_bp.route("/api/quiz/submit", methods=["POST"])
@login_required
def submit_quiz():
    student_id = get_current_student_id()
    data = request.get_json()
    skill_id = data.get("skill_id")
    answers = data.get("answers", [])  # [{question_id, selected_answer, time_taken}]

    if not skill_id or not answers:
        return jsonify({"error": "Invalid quiz submission"}), 400

    conn = get_db()
    c = conn.cursor()

    results = []
    correct_count = 0

    for ans in answers:
        question_id = ans.get("question_id")
        selected = ans.get("selected_answer", "").upper()
        time_taken = ans.get("time_taken_seconds", 0)

        c.execute("SELECT correct_answer, explanation FROM quiz_questions WHERE id=?", (question_id,))
        q = c.fetchone()
        if not q:
            continue

        is_correct = selected == q["correct_answer"].upper()
        if is_correct:
            correct_count += 1

        c.execute("""
            INSERT INTO quiz_attempts (student_id, skill_id, question_id, selected_answer, is_correct, time_taken_seconds)
            VALUES (?,?,?,?,?,?)
        """, (student_id, skill_id, question_id, selected, int(is_correct), time_taken))

        results.append({
            "question_id": question_id,
            "selected": selected,
            "correct_answer": q["correct_answer"],
            "is_correct": is_correct,
            "explanation": q["explanation"]
        })

    conn.commit()
    conn.close()

    # Update mastery using DKT
    mastery_updates = []
    for r in results:
        updated = update_mastery(student_id, skill_id, r["is_correct"])
        mastery_updates.append(updated)

    final_mastery = mastery_updates[-1] if mastery_updates else {}

    # Get updated recommendations
    recs = get_recommended_skills(student_id, limit=3)

    return jsonify({
        "results": results,
        "score": correct_count,
        "total": len(results),
        "accuracy": round(correct_count / len(results) * 100, 1) if results else 0,
        "mastery_update": final_mastery,
        "recommendations": recs
    }), 200


@learning_bp.route("/api/session/log", methods=["POST"])
@login_required
def log_session():
    student_id = get_current_student_id()
    data = request.get_json()
    skill_id = data.get("skill_id")
    session_type = data.get("session_type", "reading")
    duration = data.get("duration_minutes", 0)
    completion = data.get("completion_percent", 0.0)
    notes = data.get("notes", "")

    conn = get_db()
    c = conn.cursor()
    c.execute("""
        INSERT INTO learning_sessions (student_id, skill_id, session_type, duration_minutes, completion_percent, notes)
        VALUES (?,?,?,?,?,?)
    """, (student_id, skill_id, session_type, duration, completion, notes))

    # Also passively update mastery based on study time
    if duration >= 10:
        c.execute("""
            INSERT INTO student_mastery (student_id, skill_id, mastery_score, attempts, correct)
            VALUES (?,?, 0.15, 1, 0)
            ON CONFLICT(student_id, skill_id) DO UPDATE SET
            mastery_score = MIN(mastery_score + 0.05, 1.0),
            last_updated = datetime('now')
        """, (student_id, skill_id))

    conn.commit()
    conn.close()
    return jsonify({"message": "Session logged"}), 200


@learning_bp.route("/api/performance/history", methods=["GET"])
@login_required
def performance_history():
    student_id = get_current_student_id()
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT qa.attempted_at, qa.is_correct, qa.time_taken_seconds,
               sn.skill_name, sn.topic
        FROM quiz_attempts qa
        JOIN skill_nodes sn ON qa.skill_id=sn.id
        WHERE qa.student_id=?
        ORDER BY qa.attempted_at DESC LIMIT 50
    """, (student_id,))
    history = [dict(r) for r in c.fetchall()]

    c.execute("""
        SELECT DATE(attempted_at) as date,
               COUNT(*) as total,
               SUM(is_correct) as correct
        FROM quiz_attempts
        WHERE student_id=?
        GROUP BY DATE(attempted_at)
        ORDER BY date DESC LIMIT 14
    """, (student_id,))
    daily_stats = [dict(r) for r in c.fetchall()]

    conn.close()
    return jsonify({"history": history, "daily_stats": daily_stats}), 200
