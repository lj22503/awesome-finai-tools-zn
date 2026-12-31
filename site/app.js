(() => {
  'use strict';

  const STORAGE_KEY = 'finai_bazaar_toolbox_v1';

  const state = {
    data: null,
    view: 'tools',
    search: '',
    role: 'all',
    scenario: 'all',
    category: 'all',
    type: 'all',
    costFilter: 'all',
    sort: 'default',
    tray: new Set(),
    activeToolId: null,
  };

  const els = {};

  function cacheElements() {
    const ids = [
      'repoLink', 'statTotal', 'statMcp', 'statFree', 'statNoKey',
      'statInstWrap', 'statInst', 'statUpdated', 'loadError', 'loadErrorMsg',
      'viewTabs', 'instTabBtn', 'toolsView', 'institutionsView', 'instGrid',
      'combosRow', 'searchInput', 'clearSearchBtn', 'categorySelect',
      'typeSelect', 'costSelect', 'sortSelect', 'rolePills', 'scenarioPills',
      'resultsSummary', 'resetFiltersBtn', 'cardsGrid', 'emptyState',
      'emptyResetBtn', 'footerMeta', 'trayFab', 'trayCount',
      'detailBackdrop', 'detailDrawer', 'drawerBadges', 'drawerTitle',
      'drawerMaintainer', 'drawerBody', 'closeDetailBtn', 'drawerTrayBtn',
      'drawerRepoBtn', 'trayBackdrop', 'trayDrawer', 'traySubCount',
      'trayBody', 'closeTrayBtn', 'copyMdBtn', 'downloadMdBtn',
      'clearTrayBtn', 'toast',
    ];
    for (const id of ids) {
      els[id] = document.getElementById(id);
    }
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function safeUrl(value) {
    if (!value || typeof value !== 'string') return '';
    try {
      const parsed = new URL(value);
      return (parsed.protocol === 'https:' || parsed.protocol === 'http:') ? parsed.href : '';
    } catch {
      return '';
    }
  }

  let toastTimer = null;
  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.hidden = true;
    }, 2200);
  }

  async function copyText(text, successMsg = '已复制到剪贴板') {
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      showToast(successMsg);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand('copy');
        showToast(successMsg);
      } catch {
        showToast('复制失败，请手动选中复制');
      }
      document.body.removeChild(ta);
    }
  }

  function loadTray() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (Array.isArray(saved)) {
        state.tray = new Set(saved.filter((id) => typeof id === 'string'));
      }
    } catch {
      state.tray = new Set();
    }
  }

  function saveTray() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...state.tray]));
    } catch {
      // ignore quota errors
    }
  }

  function costBadgeClass(cost) {
    if (cost === 'free' || cost === 'open_source') return 'badge-free';
    if (cost === 'free_limited' || cost === 'freemium') return 'badge-limited';
    if (cost === 'paid') return 'badge-paid';
    return 'badge-neutral';
  }

  function getFilteredTools({ ignoreRole = false, ignoreScenario = false } = {}) {
    if (!state.data) return [];
    const q = state.search.trim().toLowerCase();

    const list = state.data.tools.filter((t) => {
      if (!ignoreRole && state.role !== 'all' && !t.roles.includes(state.role)) return false;
      if (!ignoreScenario && state.scenario !== 'all' && !t.scenarios.includes(state.scenario)) return false;
      if (state.category !== 'all' && t.category !== state.category) return false;
      if (state.type !== 'all' && t.type !== state.type) return false;
      if (state.costFilter === 'free' && !['free', 'open_source'].includes(t.cost)) return false;
      if (state.costFilter === 'no_key' && t.apiKeyMode !== 'no_key') return false;
      if (q) {
        const hay = [
          t.name, t.id, t.description, t.maintainer, t.categoryLabel,
          t.typeLabel, t.installCommand, t.accessMethod, ...(t.tags || []),
        ].join(' ').toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (state.sort === 'name_asc') {
      list.sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'));
    } else if (state.sort === 'free_first') {
      const rank = (c) => (c === 'free' || c === 'open_source' ? 0 : c === 'free_limited' ? 1 : c === 'freemium' ? 2 : 3);
      list.sort((a, b) => rank(a.cost) - rank(b.cost));
    } else if (state.sort === 'nokey_first') {
      const rank = (k) => (k === 'no_key' ? 0 : k === 'optional' ? 1 : k === 'unknown' ? 2 : 3);
      list.sort((a, b) => rank(a.apiKeyMode) - rank(b.apiKeyMode));
    }
    return list;
  }

  function renderStats() {
    const d = state.data;
    els.statTotal.textContent = d.totalCount;
    const mcpCount = d.tools.filter((t) => t.type === 'mcp').length;
    els.statMcp.textContent = mcpCount;
    els.statFree.textContent = d.freeCount;
    els.statNoKey.textContent = d.noKeyCount;
    els.statUpdated.textContent = d.updatedAt || '--';
    if (d.repoUrl && safeUrl(d.repoUrl)) {
      els.repoLink.href = safeUrl(d.repoUrl);
    }
    if (d.institutionCount > 0) {
      els.statInstWrap.hidden = false;
      els.statInst.textContent = d.institutionCount;
      els.instTabBtn.hidden = false;
    }
    els.footerMeta.textContent = `版本 ${d.repoVersion || d.updatedAt} · 共 ${d.totalCount} 个工具`;
  }

  function renderSelects() {
    const d = state.data;
    els.categorySelect.innerHTML = d.categories
      .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.label)} (${c.count})</option>`)
      .join('');
    els.typeSelect.innerHTML = d.types
      .map((t) => `<option value="${escapeHtml(t.id)}">${escapeHtml(t.label)} (${t.count})</option>`)
      .join('');
  }

  function renderCombos() {
    const d = state.data;
    els.combosRow.innerHTML = (d.combos || []).map((combo) => `
      <button type="button" class="combo-card" data-combo-id="${escapeHtml(combo.id)}">
        <div class="combo-top">
          <span class="combo-badge">${escapeHtml(combo.badge)}</span>
          <span class="combo-count">${combo.toolIds.length} 个工具</span>
        </div>
        <div class="combo-title">${escapeHtml(combo.title)}</div>
        <div class="combo-sub">${escapeHtml(combo.subtitle)}</div>
      </button>
    `).join('');
  }

  function renderPills() {
    const d = state.data;
    const roleBase = getFilteredTools({ ignoreRole: true });
    const scenBase = getFilteredTools({ ignoreScenario: true });

    els.rolePills.innerHTML = d.roles.map((r) => {
      const count = r.id === 'all' ? roleBase.length : roleBase.filter((t) => t.roles.includes(r.id)).length;
      const active = state.role === r.id ? 'active' : '';
      return `<button type="button" class="pill ${active}" data-role="${escapeHtml(r.id)}" title="${escapeHtml(r.desc || '')}">
        <span>${escapeHtml(r.label)}</span>
        <span class="pill-count">${count}</span>
      </button>`;
    }).join('');

    els.scenarioPills.innerHTML = d.scenarios.map((s) => {
      const count = s.id === 'all' ? scenBase.length : scenBase.filter((t) => t.scenarios.includes(s.id)).length;
      const active = state.scenario === s.id ? 'active' : '';
      return `<button type="button" class="pill ${active}" data-scenario="${escapeHtml(s.id)}" title="${escapeHtml(s.desc || '')}">
        <span>${escapeHtml(s.label)}</span>
        <span class="pill-count">${count}</span>
      </button>`;
    }).join('');
  }

  function renderCards() {
    const list = getFilteredTools();
    const total = state.data.totalCount;
    const hasFilter = state.search.trim() !== '' || state.role !== 'all' || state.scenario !== 'all' || state.category !== 'all' || state.type !== 'all' || state.costFilter !== 'all';

    els.resultsSummary.textContent = hasFilter
      ? `匹配 ${list.length} / ${total} 个工具`
      : `当前展示全部 ${total} 个工具`;
    els.resetFiltersBtn.hidden = !hasFilter;
    els.clearSearchBtn.hidden = state.search.trim() === '';

    if (list.length === 0) {
      els.cardsGrid.innerHTML = '';
      els.emptyState.hidden = false;
      return;
    }

    els.emptyState.hidden = true;
    const roleLabelMap = Object.fromEntries(state.data.roles.map((r) => [r.id, r.label]));

    els.cardsGrid.innerHTML = list.map((t) => {
      const inTray = state.tray.has(t.id);
      const roleTags = (t.roles || []).slice(0, 2).map((rid) => roleLabelMap[rid]).filter(Boolean);
      const displayTags = [...new Set([...roleTags, ...(t.tags || []).slice(0, 3)])].slice(0, 4);
      const copyTarget = t.installCommand || t.primaryUrl;

      return `
        <article class="tool-card" data-tool-id="${escapeHtml(t.id)}">
          <div class="card-badges">
            <span class="badge badge-type">${escapeHtml(t.typeLabel)}</span>
            <span class="badge ${costBadgeClass(t.cost)}">${escapeHtml(t.costLabel)}</span>
            ${t.apiKeyMode === 'no_key' ? '<span class="badge badge-free">免 Key</span>' : ''}
            <span class="badge badge-neutral">${escapeHtml(t.categoryLabel)}</span>
          </div>
          <h3 class="card-title" data-open-detail="${escapeHtml(t.id)}">${escapeHtml(t.name)}</h3>
          <div class="card-meta">${t.maintainer ? `维护方：${escapeHtml(t.maintainer)}` : '社区收录'}</div>
          <p class="card-desc">${escapeHtml(t.description || '暂无简介')}</p>
          <div class="card-tags">
            ${displayTags.map((tag) => `<span class="mini-tag">${escapeHtml(tag)}</span>`).join('')}
          </div>
          <div class="card-actions">
            <button type="button" class="btn-soft" data-open-detail="${escapeHtml(t.id)}">详情</button>
            <button type="button" class="btn-soft ${inTray ? 'in-tray' : ''}" data-toggle-tray="${escapeHtml(t.id)}">
              ${inTray ? '✓ 已在工具箱' : '+ 加入工具箱'}
            </button>
            ${copyTarget ? `<button type="button" class="btn-soft" data-copy-quick="${escapeHtml(t.id)}">${t.installCommand ? '复制安装' : '复制链接'}</button>` : ''}
          </div>
        </article>
      `;
    }).join('');
  }

  function renderInstitutions() {
    const insts = state.data.institutions || [];
    els.instGrid.innerHTML = insts.map((inst) => {
      const url = safeUrl(inst.url);
      return `
        <article class="inst-card">
          <h3>${url ? `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(inst.name)} ↗</a>` : escapeHtml(inst.name)}</h3>
          <div class="inst-meta">
            ${escapeHtml(inst.type || '金融机构')}
            ${inst.skillCount != null ? ` · ${escapeHtml(inst.skillCount)} 个 Skill` : ''}
          </div>
          <p class="inst-desc">${escapeHtml(inst.capabilities || inst.access || '详见仓库 institution-skills.json')}</p>
        </article>
      `;
    }).join('');
  }

  function updateTrayBadge() {
    const validIds = state.data
      ? [...state.tray].filter((id) => state.data.tools.some((t) => t.id === id))
      : [...state.tray];
    els.trayCount.textContent = validIds.length;
    els.traySubCount.textContent = validIds.length;
  }

  function renderTrayBody() {
    const toolMap = new Map(state.data.tools.map((t) => [t.id, t]));
    const items = [...state.tray].map((id) => toolMap.get(id)).filter(Boolean);
    if (items.length === 0) {
      els.trayBody.innerHTML = '<div class="tray-empty">工具箱还是空的。点击任意工具卡片的「+ 加入工具箱」，或直接选用上方「新手直达组合」。</div>';
      return;
    }
    els.trayBody.innerHTML = items.map((t) => `
      <div class="tray-item">
        <div>
          <div class="tray-item-title">${escapeHtml(t.name)}</div>
          <div class="tray-item-meta">${escapeHtml(t.typeLabel)} · ${escapeHtml(t.costLabel)} · ${escapeHtml(t.categoryLabel)}</div>
        </div>
        <button type="button" class="btn-link danger-link" data-remove-tray="${escapeHtml(t.id)}">移除</button>
      </div>
    `).join('');
  }

  function buildToolboxMarkdown() {
    const toolMap = new Map(state.data.tools.map((t) => [t.id, t]));
    const items = [...state.tray].map((id) => toolMap.get(id)).filter(Boolean);
    if (items.length === 0) return '';

    const lines = [
      '# 我的金融 AI 工具组合',
      '',
      `> 导出自 [FinAI Bazaar](${state.data.repoUrl}) · 共 ${items.length} 个工具 · 数据更新于 ${state.data.updatedAt}`,
      '',
    ];
    for (const t of items) {
      const link = safeUrl(t.primaryUrl);
      const heading = link ? `[${t.name}](${link})` : t.name;
      lines.push(`## ${heading}`);
      lines.push(`- **类型**：${t.typeLabel} | **分类**：${t.categoryLabel} | **费用**：${t.costLabel} | **鉴权**：${t.apiKeyLabel}`);
      if (t.description) lines.push(`- **简介**：${t.description}`);
      if (t.installCommand) lines.push(`- **安装**：\`${t.installCommand}\``);
      lines.push('');
    }
    return lines.join('\n').trim() + '\n';
  }

  function openDetail(toolId) {
    const tool = state.data.tools.find((t) => t.id === toolId);
    if (!tool) return;
    state.activeToolId = toolId;

    const roleMap = Object.fromEntries(state.data.roles.map((r) => [r.id, r.label]));
    const scenMap = Object.fromEntries(state.data.scenarios.map((s) => [s.id, s.label]));

    els.drawerBadges.innerHTML = `
      <span class="badge badge-type">${escapeHtml(tool.typeLabel)}</span>
      <span class="badge ${costBadgeClass(tool.cost)}">${escapeHtml(tool.costLabel)}</span>
      <span class="badge badge-neutral">${escapeHtml(tool.apiKeyLabel)}</span>
      <span class="badge badge-neutral">${escapeHtml(tool.categoryLabel)}</span>
    `;
    els.drawerTitle.textContent = tool.name;
    els.drawerMaintainer.textContent = tool.maintainer ? `维护方：${tool.maintainer}` : `ID：${tool.id}`;

    const sections = [];
    if (tool.description) {
      sections.push(`<div class="detail-section"><h3>简介</h3><p>${escapeHtml(tool.description)}</p></div>`);
    }
    if (tool.installCommand) {
      sections.push(`
        <div class="detail-section">
          <h3>快速安装 / 接入</h3>
          <div class="code-box">
            <code>${escapeHtml(tool.installCommand)}</code>
            <button type="button" class="copy-mini" data-copy-raw="${escapeHtml(tool.installCommand)}">复制</button>
          </div>
        </div>
      `);
    }
    if (tool.alternatives && tool.alternatives.length > 0) {
      sections.push(`
        <div class="detail-section">
          <h3>其他安装方式</h3>
          <div class="code-box">
            <code>${escapeHtml(tool.alternatives.join('\n'))}</code>
            <button type="button" class="copy-mini" data-copy-raw="${escapeHtml(tool.alternatives.join('\n'))}">复制</button>
          </div>
        </div>
      `);
    }
    if (tool.verification) {
      sections.push(`
        <div class="detail-section">
          <h3>验证命令</h3>
          <div class="code-box">
            <code>${escapeHtml(tool.verification)}</code>
            <button type="button" class="copy-mini" data-copy-raw="${escapeHtml(tool.verification)}">复制</button>
          </div>
        </div>
      `);
    }
    if (tool.accessMethod) {
      sections.push(`<div class="detail-section"><h3>接入方式</h3><p>${escapeHtml(tool.accessMethod)}</p></div>`);
    }
    if (tool.pricingNote) {
      sections.push(`<div class="detail-section"><h3>费用说明</h3><p>${escapeHtml(tool.pricingNote)}</p></div>`);
    }
    if (tool.inputSummary) {
      sections.push(`<div class="detail-section"><h3>输入</h3><p>${escapeHtml(tool.inputSummary)}</p></div>`);
    }
    if (tool.outputSummary) {
      sections.push(`<div class="detail-section"><h3>输出</h3><p>${escapeHtml(tool.outputSummary)}</p></div>`);
    }

    const rLabels = (tool.roles || []).map((id) => roleMap[id]).filter(Boolean);
    const sLabels = (tool.scenarios || []).map((id) => scenMap[id]).filter(Boolean);
    if (rLabels.length || sLabels.length) {
      sections.push(`
        <div class="detail-section">
          <h3>适用角色与场景</h3>
          <div class="card-tags">
            ${rLabels.map((l) => `<span class="mini-tag">角色：${escapeHtml(l)}</span>`).join('')}
            ${sLabels.map((l) => `<span class="mini-tag">场景：${escapeHtml(l)}</span>`).join('')}
          </div>
        </div>
      `);
    }
    if (tool.tags && tool.tags.length) {
      sections.push(`
        <div class="detail-section">
          <h3>标签</h3>
          <div class="card-tags">${tool.tags.map((tag) => `<span class="mini-tag">${escapeHtml(tag)}</span>`).join('')}</div>
        </div>
      `);
    }

    const links = [];
    const gh = safeUrl(tool.githubUrl);
    const off = safeUrl(tool.officialUrl);
    if (gh) links.push(`<a href="${escapeHtml(gh)}" target="_blank" rel="noopener noreferrer">GitHub 仓库 ↗</a>`);
    if (off && off !== gh) links.push(`<a href="${escapeHtml(off)}" target="_blank" rel="noopener noreferrer">官方网站 ↗</a>`);
    if (links.length) {
      sections.push(`<div class="detail-section"><h3>相关链接</h3><p>${links.join(' · ')}</p></div>`);
    }

    els.drawerBody.innerHTML = sections.join('');
    syncDrawerTrayBtn();

    const primary = safeUrl(tool.primaryUrl);
    if (primary) {
      els.drawerRepoBtn.href = primary;
      els.drawerRepoBtn.hidden = false;
    } else {
      els.drawerRepoBtn.hidden = true;
    }

    els.detailBackdrop.hidden = false;
    els.detailDrawer.hidden = false;
  }

  function syncDrawerTrayBtn() {
    if (!state.activeToolId) return;
    const inTray = state.tray.has(state.activeToolId);
    els.drawerTrayBtn.textContent = inTray ? '从工具箱移除' : '加入我的工具箱';
  }

  function closeDetail() {
    els.detailBackdrop.hidden = true;
    els.detailDrawer.hidden = true;
    state.activeToolId = null;
  }

  function openTray() {
    renderTrayBody();
    els.trayBackdrop.hidden = false;
    els.trayDrawer.hidden = false;
  }

  function closeTray() {
    els.trayBackdrop.hidden = true;
    els.trayDrawer.hidden = true;
  }

  function toggleTray(toolId) {
    if (state.tray.has(toolId)) {
      state.tray.delete(toolId);
      showToast('已从工具箱移除');
    } else {
      state.tray.add(toolId);
      showToast('已加入我的工具箱');
    }
    saveTray();
    updateTrayBadge();
    renderCards();
    syncDrawerTrayBtn();
    if (!els.trayDrawer.hidden) renderTrayBody();
  }

  function resetAllFilters() {
    state.search = '';
    state.role = 'all';
    state.scenario = 'all';
    state.category = 'all';
    state.type = 'all';
    state.costFilter = 'all';
    state.sort = 'default';
    els.searchInput.value = '';
    els.categorySelect.value = 'all';
    els.typeSelect.value = 'all';
    els.costSelect.value = 'all';
    els.sortSelect.value = 'default';
    renderPills();
    renderCards();
  }

  function bindEvents() {
    els.searchInput.addEventListener('input', (e) => {
      state.search = e.target.value;
      renderPills();
      renderCards();
    });
    els.clearSearchBtn.addEventListener('click', () => {
      state.search = '';
      els.searchInput.value = '';
      renderPills();
      renderCards();
    });
    els.categorySelect.addEventListener('change', (e) => {
      state.category = e.target.value;
      renderPills();
      renderCards();
    });
    els.typeSelect.addEventListener('change', (e) => {
      state.type = e.target.value;
      renderPills();
      renderCards();
    });
    els.costSelect.addEventListener('change', (e) => {
      state.costFilter = e.target.value;
      renderPills();
      renderCards();
    });
    els.sortSelect.addEventListener('change', (e) => {
      state.sort = e.target.value;
      renderCards();
    });
    els.resetFiltersBtn.addEventListener('click', resetAllFilters);
    els.emptyResetBtn.addEventListener('click', resetAllFilters);

    els.rolePills.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-role]');
      if (!btn) return;
      state.role = btn.dataset.role;
      renderPills();
      renderCards();
    });
    els.scenarioPills.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-scenario]');
      if (!btn) return;
      state.scenario = btn.dataset.scenario;
      renderPills();
      renderCards();
    });

    els.combosRow.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-combo-id]');
      if (!btn) return;
      const combo = (state.data.combos || []).find((c) => c.id === btn.dataset.comboId);
      if (!combo) return;
      let added = 0;
      for (const id of combo.toolIds) {
        if (!state.tray.has(id)) {
          state.tray.add(id);
          added++;
        }
      }
      saveTray();
      updateTrayBadge();
      if (combo.role) {
        state.role = combo.role;
      }
      renderPills();
      renderCards();
      showToast(added > 0 ? `已将「${combo.title}」的 ${added} 个工具加入工具箱` : `「${combo.title}」已在工具箱中`);
    });

    els.cardsGrid.addEventListener('click', (e) => {
      const detailBtn = e.target.closest('[data-open-detail]');
      if (detailBtn) {
        openDetail(detailBtn.dataset.openDetail);
        return;
      }
      const trayBtn = e.target.closest('[data-toggle-tray]');
      if (trayBtn) {
        toggleTray(trayBtn.dataset.toggleTray);
        return;
      }
      const copyBtn = e.target.closest('[data-copy-quick]');
      if (copyBtn) {
        const tool = state.data.tools.find((t) => t.id === copyBtn.dataset.copyQuick);
        if (tool) {
          copyText(
            tool.installCommand || tool.primaryUrl,
            tool.installCommand ? '已复制安装命令' : '已复制工具链接'
          );
        }
      }
    });

    els.viewTabs.addEventListener('click', (e) => {
      const tab = e.target.closest('[data-view]');
      if (!tab) return;
      state.view = tab.dataset.view;
      for (const el of els.viewTabs.querySelectorAll('.view-tab')) {
        const isActive = el.dataset.view === state.view;
        el.classList.toggle('active', isActive);
        el.setAttribute('aria-selected', String(isActive));
      }
      els.toolsView.hidden = state.view !== 'tools';
      els.institutionsView.hidden = state.view !== 'institutions';
    });

    els.drawerBody.addEventListener('click', (e) => {
      const copyBtn = e.target.closest('[data-copy-raw]');
      if (copyBtn) copyText(copyBtn.dataset.copyRaw, '命令已复制');
    });
    els.drawerTrayBtn.addEventListener('click', () => {
      if (state.activeToolId) toggleTray(state.activeToolId);
    });
    els.closeDetailBtn.addEventListener('click', closeDetail);
    els.detailBackdrop.addEventListener('click', closeDetail);

    els.trayFab.addEventListener('click', openTray);
    els.closeTrayBtn.addEventListener('click', closeTray);
    els.trayBackdrop.addEventListener('click', closeTray);
    els.trayBody.addEventListener('click', (e) => {
      const rm = e.target.closest('[data-remove-tray]');
      if (rm) toggleTray(rm.dataset.removeTray);
    });

    els.copyMdBtn.addEventListener('click', () => {
      const md = buildToolboxMarkdown();
      if (!md) {
        showToast('工具箱为空，请先添加工具');
        return;
      }
      copyText(md, '已复制 Markdown 工具箱清单');
    });
    els.downloadMdBtn.addEventListener('click', () => {
      const md = buildToolboxMarkdown();
      if (!md) {
        showToast('工具箱为空，请先添加工具');
        return;
      }
      const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `finai-toolbox-${state.data.updatedAt || 'export'}.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showToast('已下载 Markdown 清单');
    });
    els.clearTrayBtn.addEventListener('click', () => {
      state.tray.clear();
      saveTray();
      updateTrayBadge();
      renderTrayBody();
      renderCards();
      syncDrawerTrayBtn();
      showToast('已清空工具箱');
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeDetail();
        closeTray();
      }
    });
  }

  async function init() {
    cacheElements();
    loadTray();
    bindEvents();

    try {
      const resp = await fetch('./data/tools.json', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const payload = await resp.json();
      if (!payload || !Array.isArray(payload.tools)) {
        throw new Error('tools.json 数据格式无效');
      }
      state.data = payload;
      renderStats();
      renderSelects();
      renderCombos();
      renderPills();
      renderCards();
      if (payload.institutionCount > 0) renderInstitutions();
      updateTrayBadge();
    } catch (err) {
      els.loadError.hidden = false;
      els.loadErrorMsg.textContent = `加载 ./data/tools.json 失败（${err.message}）。请确认已通过 GitHub Pages 或本地 HTTP 服务访问，并已运行 python3 scripts/build_bazaar.py。`;
      els.resultsSummary.textContent = '数据加载失败';
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
