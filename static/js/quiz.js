// ========================================
// AdaptLearn AI — Quiz Page JS
// ========================================

let allSkills = [];
let masteryMap = {};
let currentSkillId = null;
let currentSkillName = '';
let questions = [];
let currentQIndex = 0;
let answers = [];
let timerInterval = null;
let questionStartTime = null;
let totalStartTime = null;

async function loadQuizPage() {
    const [skillsRes, masteryRes] = await Promise.all([
        apiFetch('/api/skills'),
        apiFetch('/api/dashboard/mastery')
    ]);
    const skillsData = await skillsRes.json();
    const masteryData = await masteryRes.json();

    allSkills = skillsData.skills;
    masteryData.profile.forEach(s => { masteryMap[s.skill_id] = s; });
    renderSkillSelector();
}

function renderSkillSelector() {
    const grid = document.getElementById('quizSkillGrid');
    grid.innerHTML = allSkills.map(s => {
        const m = masteryMap[s.id] || { mastery_percent: 0, status: 'not_started' };
        const dotColor = statusDotColor(m.status);
        return `
        <div class="quiz-skill-card" onclick="startQuiz(${s.id}, '${s.skill_name}')">
            <div style="display:flex;justify-content:center;margin-bottom:6px">
                <span style="width:10px;height:10px;border-radius:50%;background:${dotColor};display:inline-block"></span>
            </div>
            <div class="quiz-skill-card-name">${s.skill_name}</div>
            <div class="quiz-skill-card-topic">${s.topic}</div>
            <div class="quiz-skill-card-mastery">${m.mastery_percent}% mastered</div>
        </div>`;
    }).join('');
}

async function startQuiz(skillId, skillName) {
    currentSkillId = skillId;
    currentSkillName = skillName;
    currentQIndex = 0;
    answers = [];

    try {
        const res = await apiFetch(`/api/quiz/questions/${skillId}`);
        const data = await res.json();

        if (!res.ok) {
            alert(data.error || 'No questions available for this skill yet.');
            return;
        }

        questions = data.questions;
        document.getElementById('quizSelectSection').style.display = 'none';
        document.getElementById('quizResults').style.display = 'none';
        document.getElementById('quizArea').style.display = 'block';

        document.getElementById('quizSkillName').textContent = skillName;
        totalStartTime = Date.now();
        renderQuestion();
    } catch (e) {
        alert('Failed to load questions. Please try again.');
    }
}

function renderQuestion() {
    const q = questions[currentQIndex];
    const total = questions.length;

    document.getElementById('quizProgressFill').style.width = `${(currentQIndex / total) * 100}%`;
    document.getElementById('quizCounter').textContent = `Question ${currentQIndex + 1} of ${total}`;
    document.getElementById('questionNumber').textContent = `Q${currentQIndex + 1}`;
    document.getElementById('questionText').textContent = q.question;
    document.getElementById('nextBtn').style.display = 'none';

    const options = [
        { key: 'A', text: q.option_a },
        { key: 'B', text: q.option_b },
        { key: 'C', text: q.option_c },
        { key: 'D', text: q.option_d }
    ];

    document.getElementById('optionsGrid').innerHTML = options.map(o => `
        <button class="option-btn" onclick="selectOption('${o.key}', this)">
            <span class="option-label">${o.key}</span>
            <span>${o.text}</span>
        </button>`).join('');

    // Start per-question timer
    questionStartTime = Date.now();
    startTimer();
}

function startTimer() {
    if (timerInterval) clearInterval(timerInterval);
    const el = document.getElementById('quizTimer');
    timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - questionStartTime) / 1000);
        const m = String(Math.floor(elapsed / 60)).padStart(2, '0');
        const s = String(elapsed % 60).padStart(2, '0');
        el.textContent = `⏱ ${m}:${s}`;
    }, 1000);
}

function selectOption(key, btn) {
    if (timerInterval) clearInterval(timerInterval);
    const timeTaken = Math.floor((Date.now() - questionStartTime) / 1000);

    // Disable all options
    document.querySelectorAll('.option-btn').forEach(b => b.disabled = true);

    btn.classList.add('selected');
    answers.push({ question_id: questions[currentQIndex].id, selected_answer: key, time_taken_seconds: timeTaken });

    // Show next button
    document.getElementById('nextBtn').style.display = 'block';
}

function nextQuestion() {
    currentQIndex++;
    if (currentQIndex < questions.length) {
        renderQuestion();
    } else {
        submitQuiz();
    }
}

async function submitQuiz() {
    document.getElementById('quizArea').style.display = 'none';

    try {
        const res = await apiFetch('/api/quiz/submit', {
            method: 'POST',
            body: JSON.stringify({ skill_id: currentSkillId, answers })
        });
        const data = await res.json();
        renderResults(data);
    } catch (e) {
        alert('Failed to submit quiz. Please try again.');
        backToSelect();
    }
}

function renderResults(data) {
    document.getElementById('quizResults').style.display = 'block';

    const pct = data.accuracy;
    let emoji = '😐', title = 'Keep Practicing!';
    if (pct >= 80) { emoji = '🎉'; title = 'Excellent Work!'; }
    else if (pct >= 60) { emoji = '👍'; title = 'Good Job!'; }
    else if (pct < 40) { emoji = '📚'; title = 'Keep Studying!'; }

    document.getElementById('resultsEmoji').textContent = emoji;
    document.getElementById('resultsTitle').textContent = title;
    document.getElementById('resultsScore').textContent = `${data.score} / ${data.total} correct · ${pct}% accuracy`;

    // Mastery update
    const mu = data.mastery_update || {};
    const masteryPct = Math.round((mu.mastery_score || 0) * 100);
    document.getElementById('resultsMasteryPct').textContent = masteryPct + '%';
    setTimeout(() => {
        document.getElementById('resultsMasteryBar').style.width = masteryPct + '%';
    }, 300);

    // Per-question results
    const answersEl = document.getElementById('resultsAnswers');
    answersEl.innerHTML = data.results.map((r, i) => {
        const q = questions[i];
        const optMap = { A: q.option_a, B: q.option_b, C: q.option_c, D: q.option_d };
        return `
        <div class="result-item ${r.is_correct ? 'correct' : 'wrong'}">
            <div class="result-item-label">
                ${r.is_correct ? '✅' : '❌'} Q${i + 1}: ${r.is_correct ? 'Correct' : 'Wrong'}
                ${!r.is_correct ? `— Correct: ${r.correct_answer} (${optMap[r.correct_answer] || ''})` : ''}
            </div>
            ${r.explanation ? `<div class="result-item-explanation">💡 ${r.explanation}</div>` : ''}
        </div>`;
    }).join('');

    // Recommendations
    const recsEl = document.getElementById('resultsRecs');
    if (data.recommendations && data.recommendations.length) {
        recsEl.innerHTML = data.recommendations.map(r => `
            <div class="rec-item" onclick="startQuiz(${r.skill_id}, '${r.skill_name}')">
                <div class="rec-item-header">
                    <span class="rec-skill-name">${r.skill_name}</span>
                    <span class="rec-topic">${r.topic}</span>
                </div>
                <div class="rec-reason">${r.reason}</div>
            </div>`).join('');
    } else {
        recsEl.innerHTML = '<div style="color:var(--text-muted);font-size:13px">Great — no urgent recommendations right now!</div>';
    }
}

function retakeQuiz() {
    document.getElementById('quizResults').style.display = 'none';
    startQuiz(currentSkillId, currentSkillName);
}

function backToSelect() {
    document.getElementById('quizResults').style.display = 'none';
    document.getElementById('quizArea').style.display = 'none';
    document.getElementById('quizSelectSection').style.display = 'block';
    if (timerInterval) clearInterval(timerInterval);
}

loadQuizPage();
