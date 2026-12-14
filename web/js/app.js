/* =========================================================
   专注学习助手 · 交互逻辑
   ========================================================= */
(function () {
    'use strict';

    const API_HEADERS = { 'X-Focus-Study': '1' };
    const STORE_KEY = 'focus-stats-v1';
    const { famous, mottos } = window.FOCUS_QUOTES;

    const $ = (sel, root = document) => root.querySelector(sel);
    const pad = (n) => String(n).padStart(2, '0');
    const todayKey = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

    // ---------------- 状态 ----------------
    const sessionStart = Date.now();
    let lastTick = sessionStart;
    let canLeave = false;

    // ---------------- 主题 ----------------
    $('#btnTheme').addEventListener('click', () => {
        const light = document.documentElement.classList.toggle('light');
        localStorage.setItem('focus-theme', light ? 'light' : 'dark');
    });

    // ---------------- 本地统计（今日专注 / 次数 / 连续打卡） ----------------
    const stats = (() => {
        let data;
        try { data = JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { data = {}; }
        data.days = data.days || {};
        data.sessions = data.sessions || {};
        return data;
    })();

    function saveStats() {
        // 只保留最近 400 天
        const keys = Object.keys(stats.days).sort();
        keys.slice(0, Math.max(0, keys.length - 400)).forEach((k) => { delete stats.days[k]; delete stats.sessions[k]; });
        localStorage.setItem(STORE_KEY, JSON.stringify(stats));
    }

    stats.sessions[todayKey()] = (stats.sessions[todayKey()] || 0) + 1;
    saveStats();

    function streakDays() {
        let n = 1; // 今天正在学习，算一天
        const d = new Date();
        for (;;) {
            d.setDate(d.getDate() - 1);
            if ((stats.days[todayKey(d)] || 0) >= 60) n++; else break;
        }
        return n;
    }

    function formatDuration(sec) {
        const h = Math.floor(sec / 3600);
        const m = Math.floor((sec % 3600) / 60);
        return h > 0 ? `${h}h${m ? m + 'm' : ''}` : `${m}m`;
    }

    // ---------------- 时钟 & 计时 ----------------
    const clockParts = {
        h: $('#clock [data-unit="h"]'), m: $('#clock [data-unit="m"]'), s: $('#clock [data-unit="s"]'),
    };
    const timerParts = {
        h: $('#timer [data-unit="h"]'), m: $('#timer [data-unit="m"]'), s: $('#timer [data-unit="s"]'),
    };
    const WEEK = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];

    function tick() {
        const now = new Date();
        clockParts.h.textContent = pad(now.getHours());
        clockParts.m.textContent = pad(now.getMinutes());
        clockParts.s.textContent = pad(now.getSeconds());
        $('#dateText').textContent = `${now.getFullYear()}年${pad(now.getMonth() + 1)}月${pad(now.getDate())}日 · ${WEEK[now.getDay()]}`;

        const elapsed = Math.floor((now - sessionStart) / 1000);
        timerParts.h.textContent = Math.floor(elapsed / 3600);
        timerParts.m.textContent = pad(Math.floor((elapsed % 3600) / 60));
        timerParts.s.textContent = pad(elapsed % 60);
        $('#hourProgress').style.width = ((elapsed % 3600) / 36) + '%';

        // 累加到今天（休眠唤醒等跳变最多计 5 秒）
        const delta = Math.min(5000, Math.max(0, now - lastTick));
        lastTick = now.getTime();
        const key = todayKey(now);
        stats.days[key] = (stats.days[key] || 0) + delta / 1000;

        $('#statToday').textContent = formatDuration(Math.floor(stats.days[key]));
        $('#statSessions').textContent = stats.sessions[key] || 1;
        $('#statStreak').innerHTML = `${streakDays()}<small>天</small>`;
    }

    tick();
    setInterval(tick, 1000);
    setInterval(saveStats, 10000);
    window.addEventListener('pagehide', saveStats);

    // ---------------- 名言 & 激励语轮播 ----------------
    function swap(el, render) {
        el.classList.remove('is-entering');
        el.classList.add('is-leaving');
        el.addEventListener('animationend', () => {
            el.classList.remove('is-leaving');
            render();
            void el.offsetWidth;
            el.classList.add('is-entering');
        }, { once: true });
    }

    const quoteEl = $('#topQuote');
    let quoteIdx = 0;
    function renderQuote() {
        const q = famous[quoteIdx];
        const text = $('.quote-text', quoteEl);
        text.textContent = q.text;
        text.classList.toggle('en', /^[\x00-\x7F]+$/.test(q.text));
        $('.quote-author', quoteEl).textContent = q.author;
    }
    renderQuote();
    quoteEl.classList.add('is-entering');
    setInterval(() => swap(quoteEl, () => { quoteIdx = (quoteIdx + 1) % famous.length; renderQuote(); }), 15000);

    const mottoEl = $('#motto');
    let mottoIdx = 0;
    mottoEl.textContent = mottos[0];
    setInterval(() => swap(mottoEl, () => { mottoIdx = (mottoIdx + 1) % mottos.length; mottoEl.textContent = mottos[mottoIdx]; }), 10000);

    // ---------------- 提示 ----------------
    function toast(message, isError = false) {
        const el = document.createElement('div');
        el.className = 'toast' + (isError ? ' is-error' : '');
        el.textContent = message;
        $('#toastHost').replaceChildren(el);
        setTimeout(() => el.remove(), 2800);
    }

    // ---------------- 学习工具 ----------------
    const toolList = $('#toolList');
    const ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';

    function escapeHtml(s) {
        return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    }

    async function loadTools() {
        let apps;
        try {
            const res = await fetch('/api/apps', { headers: API_HEADERS });
            if (!res.ok) throw new Error(res.status);
            apps = await res.json();
        } catch {
            toolList.innerHTML = '<li class="tool-empty">未连接到本地服务<br>请通过 <code>start.bat</code> 启动</li>';
            return;
        }
        if (!apps.length) {
            toolList.innerHTML = '<li class="tool-empty">还没有配置学习工具<br>点击下方添加你常用的软件或网址<br><button class="tool-empty-btn" id="btnAddFirstTool" type="button">+ 添加学习工具</button></li>';
            const firstBtn = $('#btnAddFirstTool', toolList);
            if (firstBtn) firstBtn.addEventListener('click', openManageToolsModal);
            return;
        }
        toolList.innerHTML = apps.map((a) => `
            <li>
                <button class="tool" type="button" data-key="${escapeHtml(a.key)}" data-name="${escapeHtml(a.name)}">
                    <span class="tool-icon">${escapeHtml(a.icon)}</span>
                    <span class="tool-name">${escapeHtml(a.name)}</span>
                    <span class="tool-go">打开${ARROW}</span>
                </button>
            </li>`).join('');
    }

    toolList.addEventListener('click', async (e) => {
        const btn = e.target.closest('.tool');
        if (!btn || btn.classList.contains('is-busy')) return;
        const { key, name } = btn.dataset;
        btn.classList.add('is-busy');
        try {
            const res = await fetch('/api/launch?app=' + encodeURIComponent(key), { method: 'POST', headers: API_HEADERS });
            const data = await res.json().catch(() => ({}));
            if (res.ok && data.ok) toast(`已启动 ${name}，学习愉快`);
            else toast(`启动失败：${data.error || '请检查 ' + name + ' 是否已安装'}`, true);
        } catch {
            toast('启动失败：未连接到本地服务', true);
        } finally {
            setTimeout(() => btn.classList.remove('is-busy'), 1200);
        }
    });

    loadTools();

    // ---------------- 自定义学习工具弹窗 ----------------
    const ICON_PRESETS = ['📘', '🔍', '🎓', '📝', '💻', '🌐', '🎧', '📐', '📚', '⚡'];

    async function openManageToolsModal() {
        const modal = openModal(`
            <div class="modal-header">
                <div class="modal-title">自定义学习工具</div>
                <button class="modal-x" data-act="close" type="button" aria-label="关闭">&times;</button>
            </div>
            <ul class="manage-list" id="manageList">
                <li class="tool-empty">正在加载…</li>
            </ul>
            <form class="manage-form" id="manageForm">
                <div class="form-grid">
                    <label class="field">
                        <span class="field-label">工具名称</span>
                        <input class="field-input" id="toolName" type="text" maxlength="40" placeholder="例如：Obsidian / 哔哩哔哩课堂" required>
                    </label>
                    <label class="field">
                        <span class="field-label">图标</span>
                        <input class="field-input is-icon" id="toolIcon" type="text" maxlength="8" value="📘">
                    </label>
                </div>
                <div class="icon-picker" id="iconPicker">
                    ${ICON_PRESETS.map((ic) => `<button class="icon-chip${ic === '📘' ? ' is-active' : ''}" type="button" data-icon="${ic}">${ic}</button>`).join('')}
                </div>
                <div class="field">
                    <span class="field-label">程序路径或网址</span>
                    <div class="input-group">
                        <input class="field-input" id="toolTarget" type="text" placeholder="选择 .exe / .lnk，或输入 https://..." required>
                        <button class="btn-browse" id="btnBrowseTool" type="button">浏览文件</button>
                    </div>
                    <span class="form-hint">支持本地程序（.exe / .lnk）、网址（https://...）或系统命令</span>
                </div>
                <div class="form-footer">
                    <button class="btn btn-primary" id="btnSaveTool" type="submit">添加工具</button>
                    <button class="btn btn-ghost" id="btnCancelEdit" type="button" hidden>取消编辑</button>
                </div>
            </form>`);

        const dialog = $('.modal', modal.el);
        dialog.classList.add('modal-wide');
        $('[data-act="close"]', modal.el).addEventListener('click', modal.close);

        const listEl = $('#manageList', modal.el);
        const formEl = $('#manageForm', modal.el);
        const nameInput = $('#toolName', modal.el);
        const iconInput = $('#toolIcon', modal.el);
        const targetInput = $('#toolTarget', modal.el);
        const browseBtn = $('#btnBrowseTool', modal.el);
        const saveBtn = $('#btnSaveTool', modal.el);
        const cancelBtn = $('#btnCancelEdit', modal.el);
        const pickerEl = $('#iconPicker', modal.el);

        let editingKey = null;
        let currentApps = [];

        function syncChips() {
            const val = iconInput.value.trim();
            pickerEl.querySelectorAll('.icon-chip').forEach((chip) => {
                chip.classList.toggle('is-active', chip.dataset.icon === val);
            });
        }

        function resetForm() {
            editingKey = null;
            nameInput.value = '';
            iconInput.value = '📘';
            targetInput.value = '';
            saveBtn.textContent = '添加工具';
            cancelBtn.hidden = true;
            syncChips();
        }

        function renderManageList(apps) {
            currentApps = apps;
            if (!apps.length) {
                listEl.innerHTML = '<li class="tool-empty">暂无学习工具，在下方添加一个吧</li>';
                return;
            }
            listEl.innerHTML = apps.map((a) => `
                <li class="manage-item">
                    <span class="manage-icon">${escapeHtml(a.icon)}</span>
                    <div class="manage-info">
                        <div class="manage-name">${escapeHtml(a.name)}</div>
                        <div class="manage-target" title="${escapeHtml(a.target)}">${escapeHtml(a.target)}</div>
                    </div>
                    <div class="manage-ops">
                        <button class="btn-mini" type="button" data-op="edit" data-key="${escapeHtml(a.key)}">编辑</button>
                        <button class="btn-mini is-danger" type="button" data-op="del" data-key="${escapeHtml(a.key)}">删除</button>
                    </div>
                </li>`).join('');
        }

        pickerEl.addEventListener('click', (e) => {
            const chip = e.target.closest('.icon-chip');
            if (!chip) return;
            iconInput.value = chip.dataset.icon;
            syncChips();
        });
        iconInput.addEventListener('input', syncChips);
        cancelBtn.addEventListener('click', resetForm);

        browseBtn.addEventListener('click', async () => {
            browseBtn.disabled = true;
            browseBtn.textContent = '选择中…';
            try {
                const res = await fetch('/api/pick-file', { method: 'POST', headers: API_HEADERS });
                const data = await res.json().catch(() => ({}));
                if (!res.ok || !data.ok) {
                    toast(data.error || '无法打开文件选择器', true);
                    return;
                }
                if (data.path) {
                    targetInput.value = data.path;
                    if (!nameInput.value.trim()) {
                        const base = data.path.split(/[\\/]/).pop().replace(/\.[^.]+$/, '');
                        nameInput.value = base;
                    }
                }
            } catch {
                toast('打开文件选择器失败，请手动输入路径', true);
            } finally {
                browseBtn.disabled = false;
                browseBtn.textContent = '浏览文件';
            }
        });

        listEl.addEventListener('click', async (e) => {
            const btn = e.target.closest('[data-op]');
            if (!btn) return;
            const { op, key } = btn.dataset;
            if (op === 'edit') {
                const app = currentApps.find((a) => a.key === key);
                if (!app) return;
                editingKey = app.key;
                nameInput.value = app.name;
                iconInput.value = app.icon;
                targetInput.value = app.target;
                saveBtn.textContent = '保存修改';
                cancelBtn.hidden = false;
                syncChips();
                nameInput.focus();
                return;
            }
            if (op === 'del') {
                btn.disabled = true;
                try {
                    const res = await fetch('/api/apps?app=' + encodeURIComponent(key), {
                        method: 'DELETE',
                        headers: API_HEADERS,
                    });
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok || !data.ok) {
                        toast(data.error || '删除失败', true);
                        return;
                    }
                    if (editingKey === key) resetForm();
                    renderManageList(data.apps);
                    await loadTools();
                    toast('已删除学习工具');
                } catch {
                    toast('删除失败：未连接到本地服务', true);
                }
            }
        });

        formEl.addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = nameInput.value.trim();
            const target = targetInput.value.trim();
            const icon = iconInput.value.trim() || '📘';
            if (!name || !target) {
                toast('请填写工具名称和启动目标', true);
                return;
            }
            saveBtn.disabled = true;
            try {
                const res = await fetch('/api/apps', {
                    method: 'POST',
                    headers: { ...API_HEADERS, 'Content-Type': 'application/json' },
                    body: JSON.stringify({ key: editingKey, name, icon, target }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok || !data.ok) {
                    toast(data.error || '保存失败', true);
                    return;
                }
                const wasEdit = Boolean(editingKey);
                resetForm();
                renderManageList(data.apps);
                await loadTools();
                toast(wasEdit ? `已更新 ${name}` : `已添加 ${name}`);
            } catch {
                toast('保存失败：未连接到本地服务', true);
            } finally {
                saveBtn.disabled = false;
            }
        });

        try {
            const res = await fetch('/api/apps/manage', { headers: API_HEADERS });
            if (!res.ok) throw new Error(res.status);
            renderManageList(await res.json());
        } catch {
            listEl.innerHTML = '<li class="tool-empty">未连接到本地服务，无法加载工具列表</li>';
        }
    }

    $('#btnManageTools').addEventListener('click', openManageToolsModal);

    // ---------------- 弹窗 ----------------
    function openModal(html) {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.innerHTML = `<div class="modal" role="dialog" aria-modal="true">${html}</div>`;
        const close = () => {
            document.removeEventListener('keydown', onKey);
            overlay.classList.add('is-closing');
            setTimeout(() => overlay.remove(), 220);
        };
        const onKey = (e) => { if (e.key === 'Escape') close(); };
        overlay.addEventListener('click', (e) => { if (e.target === overlay) close(); });
        document.addEventListener('keydown', onKey);
        document.body.appendChild(overlay);
        return { el: overlay, close };
    }

    // ---------------- 退出流程 ----------------
    window.addEventListener('beforeunload', (e) => {
        if (!canLeave) { e.preventDefault(); e.returnValue = ''; }
    });

    $('#btnExit').addEventListener('click', () => {
        const mins = Math.floor((Date.now() - sessionStart) / 60000);
        const modal = openModal(`
            <div class="modal-emoji">🌱</div>
            <div class="modal-title">真的要离开吗？</div>
            <p class="modal-msg">你已经专注了 <strong>${mins}</strong> 分钟。<br>每一个专注的瞬间，都在把你带向那个你渴望成为的人。</p>
            <div class="modal-actions">
                <button class="btn btn-primary" data-act="stay" type="button">我再学一会儿</button>
                <button class="btn btn-ghost" data-act="leave" type="button">残忍离开</button>
            </div>`);
        $('[data-act="stay"]', modal.el).focus();
        $('[data-act="stay"]', modal.el).addEventListener('click', modal.close);
        $('[data-act="leave"]', modal.el).addEventListener('click', () => { modal.close(); performExit(); });
    });

    function performExit() {
        canLeave = true;
        tick();
        saveStats();

        const sessionMin = Math.floor((Date.now() - sessionStart) / 60000);
        const todayMin = Math.floor((stats.days[todayKey()] || 0) / 60);
        $('#app').classList.add('is-exiting');

        setTimeout(() => {
            const fw = document.createElement('div');
            fw.className = 'farewell';
            fw.innerHTML = `
                <div>
                    <div class="farewell-title">今天的专注，会成为明日的底气。</div>
                    <div class="farewell-stat">本次专注<b>${sessionMin}</b>分钟 · 今日累计<b>${todayMin}</b>分钟</div>
                    <div class="farewell-hint" id="farewellHint">窗口即将关闭…</div>
                </div>`;
            document.body.appendChild(fw);

            setTimeout(async () => {
                try {
                    const res = await fetch('/api/quit', { method: 'POST', headers: API_HEADERS });
                    if (!res.ok) throw new Error();
                } catch {
                    try { window.close(); } catch { /* ignore */ }
                }
                setTimeout(() => { const h = $('#farewellHint'); if (h) h.textContent = '按 Alt + F4 即可关闭窗口'; }, 1500);
            }, 2600);
        }, 1100);
    }
})();
