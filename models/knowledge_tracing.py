import math # For potential future use in more complex models, but not currently needed
from database.db import get_db # `get_db` is used to interact with the SQLite database for fetching and updating mastery data


# DKT Hyperparameters
LEARN_RATE = 0.3       # How much mastery increases per correct answer
FORGET_RATE = 0.05     # How much mastery decays per incorrect answer
SLIP_PROB = 0.1        # Probability of slipping (know but answer wrong)
GUESS_PROB = 0.2       # Probability of guessing (don't know but answer right)
MASTERY_THRESHOLD = 0.75  # Threshold to consider a skill "mastered"
AT_RISK_THRESHOLD = 0.35   # Below this = at-risk for the skill


# Knowledge Tracing functions
def update_mastery(student_id: int, skill_id: int, is_correct: bool) -> dict:
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT mastery_score, attempts, correct FROM student_mastery
        WHERE student_id=? AND skill_id=?
    """, (student_id, skill_id))
    row = c.fetchone()

    if row:
        prior = row["mastery_score"]
        attempts = row["attempts"] + 1
        correct = row["correct"] + (1 if is_correct else 0)
    else:
        prior = 0.1  # prior probability of knowing the skill
        attempts = 1
        correct = 1 if is_correct else 0

    # Bayesian update: P(know | observed)
    if is_correct:
        # Evidence of correct answer
        p_correct_know = 1 - SLIP_PROB
        p_correct_not_know = GUESS_PROB
    else:
        p_correct_know = SLIP_PROB
        p_correct_not_know = 1 - GUESS_PROB

    numerator = p_correct_know * prior
    denominator = numerator + p_correct_not_know * (1 - prior)
    posterior = numerator / denominator if denominator > 0 else prior

    # Apply learning/forgetting
    if is_correct:
        new_mastery = posterior + LEARN_RATE * (1 - posterior)
    else:
        new_mastery = posterior * (1 - FORGET_RATE)

    new_mastery = max(0.0, min(1.0, new_mastery))

    if row:
        c.execute("""
            UPDATE student_mastery
            SET mastery_score=?, attempts=?, correct=?, last_updated=datetime('now')
            WHERE student_id=? AND skill_id=?
        """, (new_mastery, attempts, correct, student_id, skill_id))
    else:
        c.execute("""
            INSERT INTO student_mastery (student_id, skill_id, mastery_score, attempts, correct)
            VALUES (?,?,?,?,?)
        """, (student_id, skill_id, new_mastery, attempts, correct))

    conn.commit()

    # Check if at-risk alert needed
    _check_and_create_intervention(c, conn, student_id, skill_id, new_mastery)
    conn.commit()
    conn.close()

    return {
        "skill_id": skill_id,
        "mastery_score": round(new_mastery, 3),
        "attempts": attempts,
        "correct": correct,
        "is_mastered": new_mastery >= MASTERY_THRESHOLD,
        "is_at_risk": new_mastery < AT_RISK_THRESHOLD and attempts >= 2
    }


def get_student_mastery_profile(student_id: int) -> list:
    """Get full mastery profile for a student across all skills."""
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT sn.id, sn.skill_name, sn.topic, sn.difficulty_level,
               COALESCE(sm.mastery_score, 0.0) as mastery_score,
               COALESCE(sm.attempts, 0) as attempts,
               COALESCE(sm.correct, 0) as correct,
               sm.last_updated
        FROM skill_nodes sn
        LEFT JOIN student_mastery sm ON sn.id=sm.skill_id AND sm.student_id=?
        ORDER BY sn.topic, sn.difficulty_level
    """, (student_id,))

    rows = c.fetchall()
    conn.close()

    profile = []
    for r in rows:
        score = r["mastery_score"]
        profile.append({
            "skill_id": r["id"],
            "skill_name": r["skill_name"],
            "topic": r["topic"],
            "difficulty_level": r["difficulty_level"],
            "mastery_score": round(score, 3),
            "mastery_percent": round(score * 100, 1),
            "attempts": r["attempts"],
            "correct": r["correct"],
            "status": _mastery_status(score, r["attempts"]),
            "last_updated": r["last_updated"]
        })
    return profile


def get_recommended_skills(student_id: int, limit: int = 3) -> list:
    """
    Recommend next skills to study based on:
    1. Skills with low mastery that have been attempted
    2. Unlocked prerequisites
    3. Skills not yet started
    """
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT sn.id, sn.skill_name, sn.topic, sn.difficulty_level,
               sn.prerequisite_id,
               COALESCE(sm.mastery_score, 0.0) as mastery_score,
               COALESCE(sm.attempts, 0) as attempts
        FROM skill_nodes sn
        LEFT JOIN student_mastery sm ON sn.id=sm.skill_id AND sm.student_id=?
        ORDER BY sn.difficulty_level ASC
    """, (student_id,))

    all_skills = c.fetchall()
    conn.close()

    mastery_map = {r["id"]: r["mastery_score"] for r in all_skills}
    recommendations = []

    for skill in all_skills:
        score = skill["mastery_score"]
        if score >= MASTERY_THRESHOLD:
            continue  # Already mastered

        prereq_id = skill["prerequisite_id"]
        prereq_mastery = mastery_map.get(prereq_id, 1.0) if prereq_id else 1.0

        if prereq_mastery < 0.4:
            continue  # Prerequisite not ready

        priority = _compute_priority(score, skill["attempts"], skill["difficulty_level"], prereq_mastery)
        recommendations.append({
            "skill_id": skill["id"],
            "skill_name": skill["skill_name"],
            "topic": skill["topic"],
            "difficulty_level": skill["difficulty_level"],
            "mastery_score": round(score, 3),
            "mastery_percent": round(score * 100, 1),
            "priority_score": priority,
            "reason": _recommendation_reason(score, skill["attempts"])
        })

    recommendations.sort(key=lambda x: x["priority_score"], reverse=True)
    return recommendations[:limit]


def get_dropout_risk(student_id: int) -> dict:
    """
    Estimate dropout risk based on:
    - Average mastery across skills
    - Number of at-risk skills
    - Recent activity
    - Quiz performance trend
    """
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        SELECT AVG(mastery_score) as avg_mastery,
               COUNT(*) as skills_attempted,
               SUM(CASE WHEN mastery_score < ? THEN 1 ELSE 0 END) as at_risk_count
        FROM student_mastery WHERE student_id=?
    """, (AT_RISK_THRESHOLD, student_id))
    mastery_data = c.fetchone()

    c.execute("""
        SELECT COUNT(*) as total, SUM(is_correct) as correct_count
        FROM quiz_attempts WHERE student_id=? AND attempted_at >= datetime('now', '-7 days')
    """, (student_id,))
    recent_quiz = c.fetchone()

    c.execute("""
        SELECT COUNT(*) as session_count, SUM(duration_minutes) as total_minutes
        FROM learning_sessions WHERE student_id=? AND session_date >= datetime('now', '-7 days')
    """, (student_id,))
    recent_sessions = c.fetchone()

    conn.close()

    avg_mastery = mastery_data["avg_mastery"] or 0.0
    skills_attempted = mastery_data["skills_attempted"] or 0
    at_risk_count = mastery_data["at_risk_count"] or 0

    total_recent = recent_quiz["total"] or 0
    correct_recent = recent_quiz["correct_count"] or 0
    recent_accuracy = correct_recent / total_recent if total_recent > 0 else 0.5

    session_count = recent_sessions["session_count"] or 0
    total_minutes = recent_sessions["total_minutes"] or 0

    # Risk score computation (0-1)
    mastery_risk = 1 - avg_mastery
    at_risk_penalty = min(at_risk_count * 0.1, 0.3)
    accuracy_risk = 1 - recent_accuracy
    engagement_risk = max(0, 1 - (session_count / 3)) * 0.3

    risk_score = (mastery_risk * 0.4 + at_risk_penalty + accuracy_risk * 0.2 + engagement_risk)
    risk_score = max(0.0, min(1.0, risk_score))

    if risk_score >= 0.7:
        risk_level = "High"
        risk_color = "danger"
    elif risk_score >= 0.4:
        risk_level = "Medium"
        risk_color = "warning"
    else:
        risk_level = "Low"
        risk_color = "success"

    return {
        "risk_score": round(risk_score, 3),
        "risk_percent": round(risk_score * 100, 1),
        "risk_level": risk_level,
        "risk_color": risk_color,
        "avg_mastery": round(avg_mastery, 3),
        "skills_attempted": skills_attempted,
        "at_risk_skills": at_risk_count,
        "recent_sessions": session_count,
        "recent_study_minutes": total_minutes,
        "recent_accuracy": round(recent_accuracy * 100, 1)
    }


def _mastery_status(score: float, attempts: int) -> str:
    if attempts == 0:
        return "not_started"
    elif score >= MASTERY_THRESHOLD:
        return "mastered"
    elif score >= 0.5:
        return "in_progress"
    elif score < AT_RISK_THRESHOLD:
        return "at_risk"
    else:
        return "learning"


def _compute_priority(mastery: float, attempts: int, difficulty: int, prereq_mastery: float) -> float:
    if attempts == 0:
        return 0.5 - difficulty * 0.05
    urgency = 1 - mastery
    prereq_boost = prereq_mastery * 0.3
    return urgency + prereq_boost - difficulty * 0.02


def _recommendation_reason(mastery: float, attempts: int) -> str:
    if attempts == 0:
        return "New topic — ready to start"
    elif mastery < AT_RISK_THRESHOLD:
        return "Needs urgent review — low mastery detected"
    elif mastery < 0.5:
        return "Keep practicing — building foundation"
    else:
        return "Almost there — close to mastery"


def _check_and_create_intervention(c, conn, student_id, skill_id, mastery_score):
    if mastery_score < AT_RISK_THRESHOLD:
        c.execute("""
            SELECT COUNT(*) FROM interventions
            WHERE student_id=? AND skill_id=? AND is_read=0
            AND created_at >= datetime('now', '-1 day')
        """, (student_id, skill_id))
        if c.fetchone()[0] == 0:
            c.execute("""
                SELECT skill_name FROM skill_nodes WHERE id=?
            """, (skill_id,))
            skill = c.fetchone()
            skill_name = skill["skill_name"] if skill else "this skill"
            c.execute("""
                INSERT INTO interventions (student_id, alert_type, message, skill_id)
                VALUES (?, 'at_risk', ?, ?)
            """, (student_id, f"Your mastery in '{skill_name}' is low ({round(mastery_score*100)}%). Consider revisiting the fundamentals.", skill_id))
