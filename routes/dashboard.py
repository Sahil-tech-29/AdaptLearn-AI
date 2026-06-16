from flask import Blueprint, render_template, jsonify, session
from utils.auth import login_required, get_current_student_id
from models.knowledge_tracing import get_student_mastery_profile, get_recommended_skills, get_dropout_risk
from database.db import get_db

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
def index():
    if "student_id" not in session:
        from flask import redirect, url_for
        return redirect(url_for("auth.login_page"))
    return render_template("dashboard.html")


@dashboard_bp.route("/api/dashboard/overview", methods=["GET"])
@login_required
def overview():
    student_id = get_current_student_id()
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT name, enrolled_course, created_at, last_active FROM students WHERE id=?", (student_id,))
    student = c.fetchone()

    c.execute("SELECT COUNT(*) as total FROM quiz_attempts WHERE student_id=?", (student_id,))
    total_attempts = c.fetchone()["total"]

    c.execute("SELECT COUNT(*) as correct FROM quiz_attempts WHERE student_id=? AND is_correct=1", (student_id,))
    correct_attempts = c.fetchone()["correct"]

    c.execute("SELECT SUM(duration_minutes) as total_mins FROM learning_sessions WHERE student_id=?", (student_id,))
    study_time = c.fetchone()["total_mins"] or 0

    c.execute("""
        SELECT COUNT(*) as unread FROM interventions
        WHERE student_id=? AND is_read=0
    """, (student_id,))
    alerts = c.fetchone()["unread"]

    conn.close()

    mastery_profile = get_student_mastery_profile(student_id)
    mastered_count = sum(1 for s in mastery_profile if s["status"] == "mastered")
    in_progress = sum(1 for s in mastery_profile if s["status"] in ("learning", "in_progress"))
    avg_mastery = sum(s["mastery_score"] for s in mastery_profile) / len(mastery_profile) if mastery_profile else 0

    dropout_risk = get_dropout_risk(student_id)

    return jsonify({
        "student": {
            "name": student["name"],
            "course": student["enrolled_course"],
            "member_since": student["created_at"],
            "last_active": student["last_active"]
        },
        "stats": {
            "total_quizzes": total_attempts,
            "quiz_accuracy": round(correct_attempts / total_attempts * 100, 1) if total_attempts else 0,
            "study_minutes": study_time,
            "unread_alerts": alerts,
            "skills_mastered": mastered_count,
            "skills_in_progress": in_progress,
            "total_skills": len(mastery_profile),
            "avg_mastery_percent": round(avg_mastery * 100, 1)
        },
        "dropout_risk": dropout_risk
    }), 200


@dashboard_bp.route("/api/dashboard/mastery", methods=["GET"])
@login_required
def mastery():
    student_id = get_current_student_id()
    profile = get_student_mastery_profile(student_id)

    # Group by topic
    topics = {}
    for skill in profile:
        t = skill["topic"]
        if t not in topics:
            topics[t] = {"topic": t, "skills": [], "avg_mastery": 0}
        topics[t]["skills"].append(skill)

    for t in topics:
        skills = topics[t]["skills"]
        topics[t]["avg_mastery"] = round(sum(s["mastery_score"] for s in skills) / len(skills) * 100, 1)

    return jsonify({
        "profile": profile,
        "topics": list(topics.values())
    }), 200


@dashboard_bp.route("/api/dashboard/recommendations", methods=["GET"])
@login_required
def recommendations():
    student_id = get_current_student_id()
    recs = get_recommended_skills(student_id, limit=5)
    return jsonify({"recommendations": recs}), 200


@dashboard_bp.route("/api/dashboard/alerts", methods=["GET"])
@login_required
def alerts():
    student_id = get_current_student_id()
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT i.id, i.alert_type, i.message, i.is_read, i.created_at,
               sn.skill_name
        FROM interventions i
        LEFT JOIN skill_nodes sn ON i.skill_id=sn.id
        WHERE i.student_id=?
        ORDER BY i.created_at DESC LIMIT 20
    """, (student_id,))
    rows = c.fetchall()
    conn.close()

    return jsonify({"alerts": [dict(r) for r in rows]}), 200


@dashboard_bp.route("/api/dashboard/alerts/<int:alert_id>/read", methods=["POST"])
@login_required
def mark_alert_read(alert_id):
    student_id = get_current_student_id()
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE interventions SET is_read=1 WHERE id=? AND student_id=?", (alert_id, student_id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Alert marked as read"}), 200
