// ========================================
// AdaptLearn AI — Shared Utilities
// ========================================

function apiFetch(url, options = {}) {
    return fetch(url, {
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
        ...options
    });
}

function formatDate(dateStr) {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

function formatTime(dateStr) {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}

function timeAgo(dateStr) {
    if (!dateStr) return '—';
    const diff = Date.now() - new Date(dateStr).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return `${Math.floor(hrs / 24)}d ago`;
}

function masteryColor(score) {
    if (score >= 0.75) return '#10b981';
    if (score >= 0.5)  return '#3b82f6';
    if (score >= 0.35) return '#f59e0b';
    return '#ef4444';
}

function statusDotColor(status) {
    const map = {
        mastered: '#10b981',
        in_progress: '#3b82f6',
        learning: '#f59e0b',
        at_risk: '#ef4444',
        not_started: '#e2e8f0'
    };
    return map[status] || '#e2e8f0';
}

function difficultyStars(level) {
    return '★'.repeat(level) + '☆'.repeat(5 - level);
}

function closeModal(id) {
    document.getElementById(id).style.display = 'none';
}

// Close modal on overlay click
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
        e.target.style.display = 'none';
    }
});

// Redirect to login if 401
async function authGuard() {
    try {
        const res = await apiFetch('/api/me');
        if (!res.ok) window.location.href = '/login';
    } catch {
        window.location.href = '/login';
    }
}

authGuard();
