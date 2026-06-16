// ========================================
// AdaptLearn AI — Mentor Page JS
// ========================================

async function loadMentorPage() {
    await loadChatHistory();
}

async function loadChatHistory() {
    try {
        const res = await apiFetch('/api/mentor/history');
        const data = await res.json();
        const container = document.getElementById('chatMessages');

        // Keep welcome message, then append history
        if (data.history.length > 0) {
            container.innerHTML = ''; // Remove welcome msg if history exists
            data.history.forEach(msg => appendMessage(msg.role, msg.message, false));
        }
        scrollToBottom();
    } catch (e) {
        console.error('Chat history load failed:', e);
    }
}

function appendMessage(role, text, scroll = true) {
    const container = document.getElementById('chatMessages');
    const isUser = role === 'user';

    const div = document.createElement('div');
    div.className = `message ${isUser ? 'user-message' : 'assistant-message'}`;
    div.innerHTML = `
        <div class="message-avatar">${isUser ? '🎓' : '🤖'}</div>
        <div class="message-bubble">${escapeHtml(text)}</div>`;

    container.appendChild(div);
    if (scroll) scrollToBottom();
}

function appendTypingIndicator() {
    const container = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = 'message assistant-message';
    div.id = 'typingIndicator';
    div.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-bubble">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>`;
    container.appendChild(div);
    scrollToBottom();
}

function removeTypingIndicator() {
    const el = document.getElementById('typingIndicator');
    if (el) el.remove();
}

function scrollToBottom() {
    const c = document.getElementById('chatMessages');
    c.scrollTop = c.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    if (!message) return;

    input.value = '';
    input.style.height = 'auto';

    appendMessage('user', message);
    appendTypingIndicator();

    const btn = document.getElementById('sendBtn');
    btn.disabled = true;

    try {
        const res = await apiFetch('/api/mentor/chat', {
            method: 'POST',
            body: JSON.stringify({ message })
        });
        const data = await res.json();
        removeTypingIndicator();
        appendMessage('assistant', data.response || 'Sorry, I could not process that.');
    } catch (e) {
        removeTypingIndicator();
        appendMessage('assistant', 'Connection error. Please try again.');
    } finally {
        btn.disabled = false;
        input.focus();
    }
}

function quickAsk(text) {
    const input = document.getElementById('chatInput');
    input.value = text;
    showPanel('chat');
    sendMessage();
}

function handleChatKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

// Auto-resize textarea
document.getElementById('chatInput').addEventListener('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

function showPanel(panel) {
    document.getElementById('panelChat').style.display = panel === 'chat' ? 'flex' : 'none';
    document.getElementById('panelPlan').style.display = panel === 'plan' ? 'flex' : 'none';

    document.getElementById('btnChat').classList.toggle('active', panel === 'chat');
    document.getElementById('btnPlan').classList.toggle('active', panel === 'plan');
}

async function generatePlan() {
    const btn = document.getElementById('generatePlanBtn');
    const content = document.getElementById('studyPlanContent');

    btn.disabled = true;
    btn.textContent = 'Generating your plan with Groq AI...';
    content.style.display = 'none';

    try {
        const res = await apiFetch('/api/mentor/study-plan');
        const data = await res.json();

        content.textContent = data.study_plan;
        content.style.display = 'block';
    } catch (e) {
        content.textContent = 'Failed to generate study plan. Please try again.';
        content.style.display = 'block';
    } finally {
        btn.disabled = false;
        btn.textContent = 'Regenerate Study Plan 🔄';
    }
}

async function clearChat() {
    if (!confirm('Clear all conversation history with Aria?')) return;
    await apiFetch('/api/mentor/clear', { method: 'POST' });
    const container = document.getElementById('chatMessages');
    container.innerHTML = `
        <div class="message assistant-message">
            <div class="message-avatar">🤖</div>
            <div class="message-bubble">
                Hi! I'm Aria, your AI Data Science Mentor. Chat cleared! What would you like to explore today?
            </div>
        </div>`;
}

loadMentorPage();
