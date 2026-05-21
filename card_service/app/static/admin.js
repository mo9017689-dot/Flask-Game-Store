const API = '';
let token = localStorage.getItem('card_admin_token');

async function api(path, opts = {}) {
    const headers = { ...(opts.headers || {}) };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const res = await fetch(API + path, { ...opts, headers });
    if (res.status === 401) {
        const u = prompt('Admin username');
        const p = prompt('Admin password');
        const login = await fetch('/admin/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: u, password: p }),
        });
        const data = await login.json();
        if (data.access_token) {
            token = data.access_token;
            localStorage.setItem('card_admin_token', token);
            return api(path, opts);
        }
    }
    return res.json();
}

async function loadStats() {
    const s = await api('/admin/api/stats');
    const el = document.querySelector('.grid.stats');
    const items = [
        ['Cards', s.cards],
        ['Owners', s.owners],
        ['Transactions', s.transactions],
        ['Frozen', s.frozen_cards],
        ['Fraud events', s.fraud_events],
        ['Suspicious', s.suspicious_txns],
    ];
    el.innerHTML = items.map(([l, v]) =>
        '<div class="glass stat-card"><h4>' + l + '</h4><p>' + v + '</p></div>'
    ).join('');
}

async function loadCards() {
    const data = await api('/admin/api/cards');
    document.getElementById('cardsList').innerHTML = data.cards.map(c =>
        '<div class="vcard ' + c.tier + '">' +
        '<div><strong>Requested by:</strong> ' + (c.requested_by || 'Unknown') + '</div>' +
        '<div class="small">' + (c.requester_email || '') + ' · User #' + (c.external_user_id || '') + '</div>' +
        '<div><strong>16-digit:</strong> ' + (c.card_number_formatted || c.masked_pan) + '</div>' +
        '<div><strong>Last 4:</strong> ' + c.last_four + '</div>' +
        '<div>Tier: ' + c.tier + ' · $' + c.balance.toFixed(2) + '</div>' +
        '<small>' + (c.is_frozen ? 'FROZEN' : 'Active') + ' · score ' + c.fraud_score + '</small>' +
        '<button class="btn danger mt" data-uuid="' + c.uuid + '" data-freeze="' + (!c.is_frozen) + '">' +
        (c.is_frozen ? 'Unfreeze' : 'Freeze') + '</button></div>'
    ).join('');
    document.querySelectorAll('[data-uuid]').forEach(btn => {
        btn.onclick = async () => {
            await api('/admin/api/freeze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
                body: JSON.stringify({ card_uuid: btn.dataset.uuid, freeze: btn.dataset.freeze === 'true' }),
            });
            loadCards();
        };
    });
}

async function loadFraud() {
    const data = await api('/admin/api/fraud-logs');
    document.getElementById('fraudList').innerHTML = data.logs.map(l =>
        '<div class="log-item"><strong>' + l.event_type + '</strong> [' + l.severity + '] ' + l.details + '</div>'
    ).join('') || '<p>No fraud events</p>';
}

async function loadAudit() {
    const data = await api('/admin/api/audit-logs');
    document.getElementById('auditList').innerHTML = data.logs.map(l =>
        '<div class="log-item">' + l.created_at + ' · ' + l.action + ' · ' + (l.details || '') + '</div>'
    ).join('');
}

function initChart() {
    const ctx = document.getElementById('spendChart');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [{
                label: 'Fictional spend',
                data: [12, 19, 8, 24, 15, 30, 22],
                borderColor: '#818cf8',
                tension: 0.35,
            }],
        },
        options: {
            plugins: { legend: { labels: { color: '#94a3b8' } } },
            scales: {
                y: { ticks: { color: '#94a3b8' } },
                x: { ticks: { color: '#94a3b8' } },
            },
        },
    });
}

document.getElementById('themeToggle')?.addEventListener('click', () => {
    const html = document.documentElement;
    html.dataset.theme = html.dataset.theme === 'light' ? 'dark' : 'light';
});

setInterval(() => {
    loadStats();
    document.getElementById('liveStatus').textContent = 'Live · ' + new Date().toLocaleTimeString();
}, 15000);

loadStats();
loadCards();
loadFraud();
loadAudit();
initChart();
