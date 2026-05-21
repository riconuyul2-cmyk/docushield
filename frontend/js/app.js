/* DocuShield — Frontend application logic */

const API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:8000/api'
    : '/api';

const state = {
    stats: null,
    activeTab: 'dashboard',
    batchFiles: [],
};

// --- Tab navigation ---
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', e => {
        e.preventDefault();
        const tab = link.dataset.tab;
        document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        link.classList.add('active');
        document.getElementById('tab-' + tab).classList.add('active');
        state.activeTab = tab;
    });
});

// --- Stats polling ---
async function fetchStats() {
    try {
        const res = await fetch(API_BASE + '/stats');
        if (!res.ok) throw new Error('stats fetch failed');
        const stats = await res.json();
        state.stats = stats;
        renderStats(stats);
    } catch (e) {
        console.warn('Stats unavailable:', e.message);
        renderMockStats();
    }
}

function renderStats(stats) {
    document.getElementById('tokenCount').textContent = formatNumber(stats.total_tokens_today);
    document.getElementById('statTokens').textContent = formatNumber(stats.total_tokens_today);
    document.getElementById('statCalls').textContent = formatNumber(stats.api_calls_today);
    document.getElementById('statReviews').textContent = stats.reviews_completed || 0;
    document.getElementById('statUptime').textContent = formatUptime(stats.uptime_seconds);

    const pct = Math.min((stats.total_tokens_today / 8_000_000) * 100, 100);
    document.getElementById('tokenBar').style.width = pct + '%';

    const agentBreakdown = stats.agent_breakdown || {};
    const maxAgent = Math.max(1, ...Object.values(agentBreakdown));
    document.querySelectorAll('.agent-card').forEach(card => {
        const agent = card.dataset.agent;
        const tokens = agentBreakdown[agent] || 0;
        card.querySelector('.agent-tokens').textContent = formatNumber(tokens);
        card.querySelector('.agent-bar-fill').style.width = ((tokens / maxAgent) * 100) + '%';
    });
}

function renderMockStats() {
    // demo numbers when backend not running
    const demo = {
        total_tokens_today: 1_847_293,
        api_calls_today: 4128,
        reviews_completed: 67,
        uptime_seconds: 86400 * 3 + 14400,
        agent_breakdown: {
            clause_extract: 542000,
            risk_score: 478000,
            juris_check: 412000,
            redline_gen: 415000,
        },
    };
    renderStats(demo);
    renderTrend([
        { date: 'Mon', tokens: 1100000 },
        { date: 'Tue', tokens: 1850000 },
        { date: 'Wed', tokens: 1430000 },
        { date: 'Thu', tokens: 2280000 },
        { date: 'Fri', tokens: 1947000 },
        { date: 'Sat', tokens: 980000 },
        { date: 'Sun', tokens: 1847000 },
    ]);
}

async function fetchTrend() {
    try {
        const res = await fetch(API_BASE + '/stats/trend?days=7');
        if (!res.ok) return;
        const { trend } = await res.json();
        renderTrend(trend.map(t => ({ date: t.date.slice(5), tokens: t.tokens })));
    } catch (e) { /* mock fallback already triggered */ }
}

function renderTrend(trend) {
    const chart = document.getElementById('trendChart');
    chart.innerHTML = '';
    const max = Math.max(...trend.map(t => t.tokens), 1);
    trend.forEach(t => {
        const bar = document.createElement('div');
        bar.className = 'trend-bar';
        bar.style.height = ((t.tokens / max) * 100) + '%';
        bar.title = t.date + ': ' + formatNumber(t.tokens) + ' tokens';
        const label = document.createElement('div');
        label.className = 'trend-bar-label';
        label.textContent = t.date;
        bar.appendChild(label);
        chart.appendChild(bar);
    });
}

function formatNumber(n) {
    if (n >= 1_000_000) return (n / 1_000_000).toFixed(2) + 'M';
    if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
    return n.toString();
}

function formatUptime(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    if (days > 0) return days + 'd ' + hours + 'h';
    return hours + 'h';
}

// --- Single review ---
document.getElementById('reviewBtn').addEventListener('click', async () => {
    const btn = document.getElementById('reviewBtn');
    const text = document.getElementById('contractInput').value.trim();
    const name = document.getElementById('contractName').value.trim();
    const out = document.getElementById('reviewOutput');

    if (!text) {
        out.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-text">Please paste contract text first</div></div>';
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Reviewing...';
    out.innerHTML = '<div class="empty-state"><span class="spinner"></span><div class="empty-text" style="margin-top:16px">4 agents analyzing contract...</div></div>';

    try {
        const res = await fetch(API_BASE + '/review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, contract_name: name || null }),
        });
        const result = await res.json();
        if (!res.ok) throw new Error(result.detail || 'Review failed');
        renderReview(result);
    } catch (e) {
        out.innerHTML = '<div class="empty-state"><div class="empty-icon">❌</div><div class="empty-text">' + escapeHtml(e.message) + '</div></div>';
    } finally {
        btn.disabled = false;
        btn.textContent = 'Review Contract';
    }
});

function renderReview(result) {
    const out = document.getElementById('reviewOutput');
    let html = '<div class="review-result">';
    html += '<h3>Review Complete</h3>';
    html += '<div style="font-size:12px;color:var(--text-muted);margin-bottom:16px">Review ID: ' + result.review_id + ' | ' + result.elapsed_seconds + 's | ' + formatNumber(result.total_tokens) + ' tokens</div>';
    html += '<h4>Complexity</h4>';
    html += '<pre>' + escapeHtml(JSON.stringify(result.complexity, null, 2)) + '</pre>';
    if (result.redline?.findings) {
        html += '<h4>Redline Synthesis</h4>';
        html += '<pre>' + escapeHtml(result.redline.findings) + '</pre>';
    }
    if (result.phase2_results?.length) {
        html += '<h4>Risk & Jurisdiction Findings</h4>';
        result.phase2_results.forEach(r => {
            html += '<div style="margin-bottom:12px"><strong>' + escapeHtml(r.role) + '</strong><pre>' + escapeHtml(r.findings || '(no output)') + '</pre></div>';
        });
    }
    html += '</div>';
    out.innerHTML = html;
}

function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// --- File upload ---
document.getElementById('fileInput').addEventListener('change', async e => {
    const file = e.target.files[0];
    if (!file) return;
    const text = await file.text();
    document.getElementById('contractInput').value = text;
    document.getElementById('contractName').value = file.name.replace(/\.[^.]+$/, '');
});

// --- Batch ---
document.getElementById('batchFiles').addEventListener('change', e => {
    state.batchFiles = Array.from(e.target.files);
    renderBatchList();
});

function renderBatchList() {
    const list = document.getElementById('batchList');
    list.innerHTML = '';
    state.batchFiles.forEach(f => {
        const item = document.createElement('div');
        item.className = 'batch-list-item';
        item.innerHTML = '<span>📄 ' + f.name + '</span><span style="color:var(--text-muted)">' + (f.size / 1024).toFixed(1) + ' KB</span>';
        list.appendChild(item);
    });
    document.getElementById('batchReviewBtn').disabled = state.batchFiles.length === 0;
}

document.getElementById('batchReviewBtn').addEventListener('click', async () => {
    if (state.batchFiles.length === 0) return;
    const btn = document.getElementById('batchReviewBtn');
    const out = document.getElementById('batchResults');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Processing batch...';
    out.innerHTML = '';

    try {
        const contracts = await Promise.all(
            state.batchFiles.slice(0, 10).map(async f => ({
                text: await f.text(),
                contract_name: f.name.replace(/\.[^.]+$/, ''),
            }))
        );
        const res = await fetch(API_BASE + '/batch-review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ contracts, parallel: true, max_concurrent: 3 }),
        });
        const result = await res.json();
        out.innerHTML = '<h4 style="margin:24px 0 12px">Batch Complete: ' + result.completed + '/' + result.total_contracts + '</h4>';
        result.results.forEach(r => {
            const div = document.createElement('div');
            div.style.cssText = 'background:var(--bg-tertiary);padding:12px;border-radius:8px;margin-bottom:8px;font-size:12px';
            div.innerHTML = r.error
                ? '<span style="color:var(--danger)">❌ ' + escapeHtml(r.error) + '</span>'
                : '<strong>' + escapeHtml(r.contract_name) + '</strong> — ' + r.chunks_analyzed + ' chunks · ' + formatNumber(r.total_tokens) + ' tokens · ' + r.elapsed_seconds + 's';
            out.appendChild(div);
        });
    } catch (e) {
        out.innerHTML = '<div style="color:var(--danger)">' + escapeHtml(e.message) + '</div>';
    } finally {
        btn.disabled = false;
        btn.textContent = 'Run Batch Review';
        state.batchFiles = [];
        renderBatchList();
    }
});

// --- Chat ---
document.getElementById('chatSendBtn').addEventListener('click', sendChat);
document.getElementById('chatInput').addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendChat();
    }
});

async function sendChat() {
    const input = document.getElementById('chatInput');
    const messages = document.getElementById('chatMessages');
    const text = input.value.trim();
    if (!text) return;

    appendChat(text, 'user');
    input.value = '';

    const placeholder = appendChat('<span class="spinner"></span>', 'assistant');

    try {
        const res = await fetch(API_BASE + '/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text }),
        });
        const result = await res.json();
        placeholder.querySelector('.chat-bubble').textContent = result.content || result.error || '(no response)';
    } catch (e) {
        placeholder.querySelector('.chat-bubble').textContent = '❌ ' + e.message;
    }
}

function appendChat(html, role) {
    const messages = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = 'chat-message ' + role;
    div.innerHTML = '<div class="chat-avatar">' + (role === 'user' ? '👤' : '⚖️') + '</div><div class="chat-bubble">' + html + '</div>';
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
}

// --- Init ---
fetchStats();
fetchTrend();
setInterval(fetchStats, 5000);
