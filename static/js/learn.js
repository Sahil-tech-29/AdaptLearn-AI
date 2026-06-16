// ========================================
// AdaptLearn AI — Learn Page JS
// ========================================

let allSkills = [];
let masteryMap = {};
let activeFilter = 'all';
let selectedSkillId = null;

async function loadLearnPage() {
    await Promise.all([loadSkills(), loadMasteryProfile()]);
    renderSkills();
    renderTopicFilters();
}

async function loadSkills() {
    const res = await apiFetch('/api/skills');
    const data = await res.json();
    allSkills = data.skills;
}

async function loadMasteryProfile() {
    const res = await apiFetch('/api/dashboard/mastery');
    const data = await res.json();
    data.profile.forEach(s => { masteryMap[s.skill_id] = s; });
}

function renderTopicFilters() {
    const topics = [...new Set(allSkills.map(s => s.topic))];
    const el = document.getElementById('topicFilter');
    topics.forEach(t => {
        const btn = document.createElement('button');
        btn.className = 'topic-btn';
        btn.dataset.topic = t;
        btn.textContent = t;
        btn.onclick = () => filterByTopic(t, btn);
        el.appendChild(btn);
    });
}

function filterByTopic(topic, btn) {
    activeFilter = topic;
    document.querySelectorAll('.topic-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderSkills();
}

// Wire up "All Topics" button
document.querySelector('[data-topic="all"]').onclick = function () {
    activeFilter = 'all';
    document.querySelectorAll('.topic-btn').forEach(b => b.classList.remove('active'));
    this.classList.add('active');
    renderSkills();
};

function renderSkills() {
    const grid = document.getElementById('skillsGrid');
    const filtered = activeFilter === 'all' ? allSkills : allSkills.filter(s => s.topic === activeFilter);

    grid.innerHTML = filtered.map(s => {
        const m = masteryMap[s.id] || { mastery_score: 0, mastery_percent: 0, status: 'not_started', attempts: 0 };
        const color = masteryColor(m.mastery_score);
        const dotColor = statusDotColor(m.status);
        const stars = difficultyStars(s.difficulty_level);

        return `
        <div class="skill-card ${m.status}" onclick="openSkillDetail(${s.id})">
            <div class="skill-card-header">
                <div class="skill-card-name">${s.skill_name}</div>
                <div class="skill-status-dot" style="background:${dotColor}" title="${m.status.replace('_',' ')}"></div>
            </div>
            <div class="skill-topic-tag">${s.topic}</div>
            <div class="skill-mastery-row">
                <div class="skill-bar-bg">
                    <div class="skill-bar-fill" style="width:${m.mastery_percent}%; background:${color}"></div>
                </div>
                <div class="skill-mastery-pct">${m.mastery_percent}%</div>
            </div>
            <div class="skill-diff">${stars} Level ${s.difficulty_level}</div>
        </div>`;
    }).join('');
}

async function openSkillDetail(skillId) {
    selectedSkillId = skillId;
    const panel = document.getElementById('skillDetailPanel');
    const content = document.getElementById('skillDetailContent');
    panel.style.display = 'block';
    content.innerHTML = '<div class="loading-pulse">Loading skill details...</div>';

    // Use grid with detail panel layout
    document.querySelector('.learn-layout').style.gridTemplateColumns = '200px 1fr 280px';

    try {
        const res = await apiFetch(`/api/skills/${skillId}`);
        const data = await res.json();
        const s = data.skill;
        const m = masteryMap[skillId] || { mastery_percent: 0, status: 'not_started', attempts: 0, correct: 0 };
        const color = masteryColor(s.mastery_score);

        content.innerHTML = `
            <div class="skill-detail-name">${s.skill_name}</div>
            <div class="skill-detail-meta">${s.topic} · ${difficultyStars(s.difficulty_level)} Level ${s.difficulty_level}</div>

            <div style="margin-bottom:16px">
                <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:6px">
                    <span>Mastery Level</span>
                    <strong style="color:${color}">${m.mastery_percent}%</strong>
                </div>
                <div class="mastery-bar-bg">
                    <div class="mastery-bar-fill" style="width:${m.mastery_percent}%;background:${color}"></div>
                </div>
                <div style="font-size:11px;color:var(--text-muted);margin-top:4px;text-transform:capitalize">
                    Status: ${(m.status || 'not_started').replace('_',' ')}
                </div>
            </div>

            <div class="skill-detail-stats">
                <div class="detail-stat">
                    <strong>${s.attempts || 0}</strong>
                    <span>Attempts</span>
                </div>
                <div class="detail-stat">
                    <strong>${s.correct || 0}</strong>
                    <span>Correct</span>
                </div>
                <div class="detail-stat">
                    <strong>${s.question_count}</strong>
                    <span>Questions</span>
                </div>
                <div class="detail-stat">
                    <strong>${s.difficulty_level}/5</strong>
                    <span>Difficulty</span>
                </div>
            </div>

            <div class="detail-actions">
                <button class="btn-primary" onclick="window.location.href='/quiz'">
                    ✏️ Take Quiz
                </button>
                <button class="btn-secondary" onclick="getAIExplanation(${skillId}, '${s.skill_name}')">
                    🤖 AI Explanation
                </button>
                <button class="btn-secondary" onclick="window.location.href='/mentor'">
                    💬 Ask Mentor
                </button>
            </div>`;
    } catch (e) {
        content.innerHTML = '<div class="loading-pulse">Failed to load skill details.</div>';
    }
}

function closeSkillPanel() {
    document.getElementById('skillDetailPanel').style.display = 'none';
    document.querySelector('.learn-layout').style.gridTemplateColumns = '200px 1fr';
    selectedSkillId = null;
}

async function getAIExplanation(skillId, skillName) {
    const modal = document.getElementById('explainModal');
    const content = document.getElementById('explainContent');
    document.getElementById('explainTitle').textContent = `🤖 AI Explanation: ${skillName}`;
    modal.style.display = 'flex';
    content.innerHTML = '<div class="loading-pulse">Generating explanation with Groq AI (LLaMA 3 70B)...</div>';

    try {
        const res = await apiFetch(`/api/mentor/explain/${skillId}`);
        const data = await res.json();
        content.textContent = data.explanation;
    } catch (e) {
        content.textContent = 'Failed to generate explanation. Please try again.';
    }
}

loadLearnPage();
