// ========================================
// AdaptLearn AI — Dashboard JS
// ========================================

async function loadDashboard() {
    setGreeting();
    await Promise.all([loadOverview(), loadMastery(), loadRecommendations(), loadAlerts()]);
}

function setGreeting() {
    const hour = new Date().getHours();
    const greet = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';
    const nameEl = document.getElementById('navUserName');
    const name = nameEl ? nameEl.textContent : '';
    document.getElementById('greetingText').textContent = `${greet}, ${name || 'Learner'}! 👋`;
    document.getElementById('greetingSubtext').textContent = "Here's your personalized learning overview.";
}

async function loadOverview() {
    try {
        const res = await apiFetch('/api/dashboard/overview');
        const data = await res.json();

        document.getElementById('statMastered').textContent = data.stats.skills_mastered;
        document.getElementById('statQuizzes').textContent = data.stats.total_quizzes;
        document.getElementById('statAccuracy').textContent = data.stats.quiz_accuracy + '%';
        document.getElementById('statStudyTime').textContent = data.stats.study_minutes + 'm';

        // Update greeting with name
        document.getElementById('greetingText').textContent =
            `${getGreetWord()}, ${data.student.name.split(' ')[0]}! 👋`;

        renderRiskCard(data.dropout_risk);
    } catch (e) {
        console.error('Overview load failed:', e);
    }
}

function getGreetWord() {
    const h = new Date().getHours();
    return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
}

function renderRiskCard(risk) {
    const circle = document.getElementById('riskCircle');
    const badge = document.getElementById('riskBadge');

    document.getElementById('riskPercent').textContent = risk.risk_percent + '%';
    circle.className = `risk-score-circle ${risk.risk_level.toLowerCase()}`;

    const colorMap = { Low: '#10b981', Medium: '#f59e0b', High: '#ef4444' };
    const bgMap = { Low: '#d1fae5', Medium: '#fef3c7', High: '#fee2e2' };

    badge.textContent = `${risk.risk_level} Risk`;
    badge.style.background = bgMap[risk.risk_level];
    badge.style.color = colorMap[risk.risk_level];

    document.getElementById('rAvgMastery').textContent = Math.round(risk.avg_mastery * 100) + '%';
    document.getElementById('rAtRisk').textContent = risk.at_risk_skills;
    document.getElementById('rSessions').textContent = risk.recent_sessions;
    document.getElementById('rAccuracy').textContent = risk.recent_accuracy + '%';
}

async function loadMastery() {
    try {
        const res = await apiFetch('/api/dashboard/mastery');
        const data = await res.json();

        const avgMastery = data.profile.length > 0
            ? data.profile.reduce((s, x) => s + x.mastery_score, 0) / data.profile.length
            : 0;
        const pct = Math.round(avgMastery * 100);

        document.getElementById('overallMasteryPct').textContent = pct + '%';
        setTimeout(() => {
            document.getElementById('overallMasteryBar').style.width = pct + '%';
        }, 200);

        const list = document.getElementById('topicMasteryList');
        list.innerHTML = '';

        data.topics.forEach(t => {
            const color = masteryColor(t.avg_mastery / 100);
            list.innerHTML += `
                <div class="topic-mastery-item">
                    <div class="topic-mastery-header">
                        <span class="topic-name">${t.topic}</span>
                        <span class="topic-pct">${t.avg_mastery}%</span>
                    </div>
                    <div class="topic-bar-bg">
                        <div class="topic-bar-fill" style="width:${t.avg_mastery}%; background:${color}"></div>
                    </div>
                </div>`;
        });
    } catch (e) {
        console.error('Mastery load failed:', e);
    }
}

async function loadRecommendations() {
    try {
        const res = await apiFetch('/api/dashboard/recommendations');
        const data = await res.json();
        const el = document.getElementById('recommendationsList');

        if (!data.recommendations.length) {
            el.innerHTML = '<div class="no-alerts">🎉 All skills mastered! Amazing work.</div>';
            return;
        }

        el.innerHTML = data.recommendations.map(r => `
            <div class="rec-item" onclick="window.location.href='/learn'">
                <div class="rec-item-header">
                    <span class="rec-skill-name">${r.skill_name}</span>
                    <span class="rec-topic">${r.topic}</span>
                </div>
                <div class="rec-reason">${r.reason}</div>
                <div class="rec-mastery">Current mastery: ${r.mastery_percent}%</div>
            </div>`).join('');
    } catch (e) {
        console.error('Recs load failed:', e);
    }
}

async function loadAlerts() {
    try {
        const res = await apiFetch('/api/dashboard/alerts');
        const data = await res.json();
        const el = document.getElementById('alertsList');
        const badge = document.getElementById('alertBadge');
        const unread = data.alerts.filter(a => !a.is_read);

        if (unread.length > 0) {
            badge.textContent = unread.length;
            badge.style.display = 'inline';
        }

        if (!data.alerts.length) {
            el.innerHTML = '<div class="no-alerts">✅ No alerts right now. Keep it up!</div>';
            return;
        }

        el.innerHTML = data.alerts.map(a => `
            <div class="alert-item ${a.is_read ? 'read' : ''}" onclick="markAlertRead(${a.id}, this)">
                <div>${a.message}</div>
                <div class="alert-item-time">${timeAgo(a.created_at)}</div>
            </div>`).join('');
    } catch (e) {
        console.error('Alerts load failed:', e);
    }
}

async function markAlertRead(id, el) {
    el.classList.add('read');
    await apiFetch(`/api/dashboard/alerts/${id}/read`, { method: 'POST' });
}

loadDashboard();
