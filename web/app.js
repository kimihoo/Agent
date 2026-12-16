(() => {
  'use strict';

  const API_BASE = '/api';
  const app = document.getElementById('app');
  const toastEl = document.getElementById('toast');
  const modalRoot = document.getElementById('modal-root');
  const overlayRoot = document.getElementById('overlay-root');

  const SEX_LABEL = { male: '男', female: '女', other: '其他' };
  const FLAG_LABEL = { high: '偏高', low: '偏低', positive: '阳性', note: '提示', normal: '正常', unknown: '待核对' };
  const CHRONIC_PRESET = ['高血压', '糖尿病', '高血脂', '脂肪肝', '痛风/高尿酸', '贫血', '甲状腺疾病'];
  const EXERCISE_PRESET = ['很少运动', '每周 1–2 次', '每周 2–3 次', '每周 4 次以上'];
  const QUICK_QUESTIONS = ['哪些指标最要紧？', '什么时候复查？', '饮食上注意什么？', '需要吃药吗？'];

  const ICONS = {
    logo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20.5s-7-4.2-7-9.8A4.2 4.2 0 0 1 12 7.6a4.2 4.2 0 0 1 7 3.1c0 5.6-7 9.8-7 9.8Z"/><path d="M7.5 12h2l1.2-2.4L13 14l1.2-2h2.3"/></svg>',
    home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 10.5 12 4l8 6.5"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/></svg>',
    file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3.5h7l4 4V20a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4.5a1 1 0 0 1 1-1Z"/><path d="M14 3.5v4h4"/><path d="M8.5 12h7M8.5 15.5h7"/></svg>',
    bell: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9a6 6 0 1 1 12 0c0 4 1.7 5.3 2.2 6H3.8C4.3 14.3 6 13 6 9Z"/><path d="M10 19a2 2 0 0 0 4 0"/></svg>',
    user: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8.5" r="3.5"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0"/></svg>',
    upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V5"/><path d="m7.5 9 4.5-4.5L16.5 9"/><path d="M4 16.5V19a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2.5"/></svg>',
    arrowLeft: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m14.5 5-7 7 7 7"/></svg>',
    arrowRight: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9.5 5 7 7-7 7"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 7h15"/><path d="M9 7V4.5h6V7"/><path d="M6.5 7 7.5 20h9L17.5 7"/><path d="M10 11v5.5M14 11v5.5"/></svg>',
    copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6a1.5 1.5 0 0 0-1.5-1.5H6A1.5 1.5 0 0 0 4.5 6v8A1.5 1.5 0 0 0 6 15.5h2.5"/></svg>',
    send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="m4 11.5 16-7-6.5 16-2.8-6.2L4 11.5Z"/><path d="m10.7 14.3 4.5-4.6"/></svg>',
    shield: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5 19 6v5.5c0 4.3-2.9 7.4-7 9-4.1-1.6-7-4.7-7-9V6l7-2.5Z"/><path d="m8.8 12 2.2 2.2 4.2-4.5"/></svg>',
    lock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/><path d="M12 14.5v2"/></svg>',
    clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
    spark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"/><path d="m18.5 15 .8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4 21 19.5H3L12 4Z"/><path d="M12 9.5v4.5"/><path d="M12 16.8v.2"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><path d="M12 7.7v.2"/></svg>',
    stethoscope: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 4v5a4 4 0 0 0 8 0V4"/><path d="M10 13v2.5a4.5 4.5 0 0 0 9 0V11"/><circle cx="19" cy="9" r="2"/></svg>',
    trend: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m4 16 5-5 3.5 3.5L20 7"/><path d="M15 7h5v5"/></svg>',
    leaf: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19.5 4.5C11 4.5 5.5 8 5.5 14.5c0 2 .8 3.7 2 5 3-4.2 6.5-6.3 9.5-7-2.8 1.8-5.2 3.8-7 6.5 6.5 1.2 10-3.5 10-14.5Z"/></svg>',
    activity: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 12h4l2-4.5 4 9 2-4.5h5"/></svg>',
    chart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 19.5V4.5"/><path d="M4.5 19.5H20"/><path d="M8 16v-4M12 16V8M16 16v-6"/></svg>',
  };

  const state = {
    meta: null,
    samples: [],
    sessionId: localStorage.getItem('dj_session_id') || null,
    session: null,
    profile: null,
    reports: [],
    reminders: [],
    screen: 'loading',
    tab: 'home',
    currentReport: null,
    trends: [],
    qaMessages: [],
    qaBusy: false,
    afterProfileSave: null,
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function icon(name, cls = '') {
    return `<span class="icon ${cls}">${ICONS[name] || ''}</span>`;
  }

  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }

  function fmtNum(value) {
    if (value === null || value === undefined || value === '') return '—';
    const n = Number(value);
    if (Number.isNaN(n)) return String(value);
    if (Number.isInteger(n)) return String(n);
    return String(Number(n.toFixed(2)));
  }

  function pad2(n) {
    return String(n).padStart(2, '0');
  }

  function dateToISO(d) {
    return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
  }

  function todayISO() {
    return dateToISO(new Date());
  }

  function addDays(dateStr, days) {
    const d = new Date(`${dateStr}T00:00:00`);
    if (Number.isNaN(d.getTime())) return dateStr;
    d.setDate(d.getDate() + Number(days || 0));
    return dateToISO(d);
  }

  function calcBmi(height, weight) {
    const h = parseFloat(height);
    const w = parseFloat(weight);
    if (!h || !w || h < 80 || h > 250 || w < 20 || w > 300) return null;
    return Math.round((w / ((h / 100) ** 2)) * 10) / 10;
  }

  function bmiCategory(bmi) {
    if (bmi === null) return { label: '填写身高体重后自动计算', cls: '' };
    if (bmi < 18.5) return { label: '偏低', cls: 'warn' };
    if (bmi < 24) return { label: '正常', cls: 'ok' };
    if (bmi < 28) return { label: '超重', cls: 'warn' };
    return { label: '肥胖', cls: 'high' };
  }

  function bmiPreviewHtml(height, weight) {
    const bmi = calcBmi(height, weight);
    const cat = bmiCategory(bmi);
    if (bmi === null) {
      return `<span>BMI</span><span class="bmi-tag">${esc(cat.label)}</span>`;
    }
    return `<span>BMI <b>${bmi}</b></span><span class="bmi-tag ${cat.cls}">${cat.label}</span>`;
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  async function api(path, { method = 'GET', json, body, headers = {} } = {}) {
    const opts = { method, headers: { ...headers } };
    if (state.sessionId) opts.headers['X-Session-Id'] = state.sessionId;
    if (json !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(json);
    } else if (body !== undefined) {
      opts.body = body;
    }
    let res;
    try {
      res = await fetch(API_BASE + path, opts);
    } catch (_) {
      throw new Error('无法连接服务，请确认后端已启动');
    }
    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = null;
    }
    if (!res.ok) {
      const detail = data && data.detail;
      if (Array.isArray(detail)) {
        throw new Error(detail.map((d) => d.msg || '').filter(Boolean).join('；') || '参数有误');
      }
      throw new Error(detail || `请求失败（${res.status}）`);
    }
    return data;
  }

  let toastTimer = null;
  function toast(message) {
    if (!message) return;
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2600);
  }

  function showLoading(text) {
    overlayRoot.innerHTML = `<div class="overlay"><div class="overlay-box"><div class="spinner"></div><div class="overlay-text">${esc(text || '处理中…')}</div></div></div>`;
  }

  function hideLoading() {
    overlayRoot.innerHTML = '';
  }

  function closeModal() {
    modalRoot.innerHTML = '';
  }

  function showConfirm({ title, message, confirmText = '确认', danger = false, onConfirm }) {
    modalRoot.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><div class="modal-card" role="dialog" aria-modal="true" aria-label="${esc(title)}"><div class="modal-title">${esc(title)}</div><div class="modal-message">${esc(message)}</div><div class="modal-actions"><button class="modal-btn" type="button" id="modalCancel">取消</button><button class="modal-btn ${danger ? 'danger' : 'primary'}" type="button" id="modalConfirm">${esc(confirmText)}</button></div></div></div>`;
    $('#modalCancel').addEventListener('click', closeModal);
    $('[data-modal-backdrop]').addEventListener('click', (e) => {
      if (e.target.hasAttribute('data-modal-backdrop')) closeModal();
    });
    $('#modalConfirm').addEventListener('click', async () => {
      closeModal();
      await onConfirm();
    });
  }

  function showInfoModal(type) {
    const service = `
      <h3>服务定位</h3>
      <p>懂检提供体检报告科普解读、健康管理建议、复查提醒与就诊摘要整理，不提供疾病诊断、处方、用药调整或在线问诊，不能替代医生面诊。</p>
      <h3>AI 与内容限制</h3>
      <p>解读由规则引擎与 AI 辅助生成，可能存在错误或遗漏，仅供健康管理参考。请勿仅凭线上解读自行调整治疗或用药。</p>
      <h3>紧急情况</h3>
      <p>如出现胸痛、呼吸困难、意识模糊、剧烈腹痛等急症，请立即拨打 120 或前往急诊。</p>
      <h3>使用规范</h3>
      <p>请确保上传的报告与健康档案属于本人，或已取得被代理人明确授权；不得用于违法或损害他人权益的用途。</p>`;
    const privacy = `
      <h3>我们处理哪些信息</h3>
      <ul>
        <li>健康档案：性别、年龄、身高体重、孕产情况、慢病、用药与症状</li>
        <li>你上传的体检报告及解析出的指标数值</li>
        <li>生成的解读、90 天行动计划、复查提醒与问答记录</li>
      </ul>
      <h3>处理目的与方式</h3>
      <p>仅用于为你生成报告解读、复查提醒与受限问答。当前 MVP 演示环境默认不接入外部 OCR/LLM，数据保存在服务端本地 SQLite；如后续配置外部模型，仅发送脱敏后的结构化指标与生成文本，不发送姓名、手机号等身份信息。</p>
      <h3>你的权利</h3>
      <p>健康信息属于敏感个人信息。你可以随时在「我的」中删除全部数据，或删除单份报告；删除后不可恢复。演示环境不会将数据用于模型训练。</p>
      <h3>单独同意</h3>
      <p>勾选同意前，请确认你已了解上述处理方式与用途。</p>`;
    modalRoot.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><div class="modal-card" role="dialog" aria-modal="true"><div class="modal-title">${type === 'service' ? '用户协议要点' : '隐私政策要点'}</div><div class="modal-message">${type === 'service' ? service : privacy}</div><div class="modal-actions"><button class="modal-btn primary" type="button" id="modalCloseBtn">我知道了</button></div></div></div>`;
    $('#modalCloseBtn').addEventListener('click', closeModal);
    $('[data-modal-backdrop]').addEventListener('click', (e) => {
      if (e.target.hasAttribute('data-modal-backdrop')) closeModal();
    });
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast('已复制到剪贴板');
      return;
    } catch (_) {
      // fall through
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand('copy');
      toast('已复制到剪贴板');
    } catch (_) {
      toast('复制失败，请长按文本手动复制');
    }
    ta.remove();
  }

  /* ---------------- Data loading ---------------- */

  async function init() {
    try {
      const [meta, samplesRes] = await Promise.all([api('/meta'), api('/demo/samples')]);
      state.meta = meta;
      state.samples = samplesRes.samples || [];
    } catch (err) {
      app.innerHTML = `<div class="screen"><div class="screen-scroll"><div class="empty-state" style="padding-top:80px"><div class="empty-ic">${icon('alert')}</div><b>无法启动应用</b><p>${esc(err.message)}</p><button class="btn btn-primary btn-sm" onclick="location.reload()">重试</button></div></div></div>`;
      return;
    }

    if (state.sessionId) {
      try {
        state.session = await api(`/sessions/${state.sessionId}`);
        if (state.session.consented) {
          await loadData();
          state.screen = 'home';
          state.tab = 'home';
          render();
          return;
        }
        state.screen = 'consent';
        render();
        return;
      } catch (err) {
        if (String(err.message).includes('不存在')) {
          localStorage.removeItem('dj_session_id');
          state.sessionId = null;
        } else {
          toast(err.message);
        }
      }
    }
    state.screen = 'consent';
    render();
  }

  async function loadData() {
    const [profileRes, reportsRes, remindersRes] = await Promise.all([api('/profile'), api('/reports'), api('/reminders')]);
    state.profile = profileRes.profile;
    state.reports = reportsRes.reports || [];
    state.reminders = remindersRes.reminders || [];
  }

  /* ---------------- Render root ---------------- */

  function render() {
    if (state.screen === 'consent') {
      app.innerHTML = consentTemplate();
      bindConsent();
    } else if (state.screen === 'review') {
      app.innerHTML = reviewTemplate();
      bindReview();
    } else if (state.screen === 'result') {
      app.innerHTML = resultTemplate();
      bindResult();
    } else {
      app.innerHTML = mainTemplate();
      bindMain();
    }
    const sc = document.getElementById('mainScroll');
    if (sc) sc.scrollTop = 0;
  }

  function goTab(tab) {
    state.tab = tab;
    state.screen = tab;
    render();
  }

  /* ---------------- Consent ---------------- */

  function consentTemplate() {
    return `<div class="screen consent-screen">
      <div class="consent-scroll">
        <div class="consent-hero">
          <div class="brand big"><span class="brand-mark">${icon('logo')}</span><div><div class="brand-name">懂检</div><div class="brand-sub">体检报告解读助手</div></div></div>
          <h1>先看懂体检报告，<br>再决定下一步</h1>
          <p>把指标箭头和医学术语，翻译成你能执行的结论、行动清单与复查提醒。</p>
          <ul class="consent-features">
            <li>${icon('check')} 指标解读与风险分层，标出优先级，不制造焦虑</li>
            <li>${icon('check')} 个性化 90 天饮食运动清单 + 复查提醒</li>
            <li>${icon('check')} 一页就诊摘要，复诊可直接给医生看</li>
          </ul>
        </div>
        <div class="card consent-card">
          <h2>知情同意与隐私说明</h2>
          <div class="consent-facts">
            <div class="fact"><span class="fact-ic">${icon('shield')}</span><div><b>服务定位</b><p>仅提供健康科普与健康管理参考，不提供疾病诊断、处方、用药或在线问诊，不能替代医生面诊。</p></div></div>
            <div class="fact"><span class="fact-ic">${icon('lock')}</span><div><b>敏感健康信息</b><p>体检报告与健康档案属于敏感个人信息，仅用于生成解读与复查提醒；演示数据保存在本地 SQLite，可随时一键删除。</p></div></div>
            <div class="fact"><span class="fact-ic">${icon('spark')}</span><div><b>AI 辅助生成</b><p>解读由规则引擎与 AI 辅助生成，可能存在误差，请结合医生面诊判断。急症请立即拨打 120。</p></div></div>
          </div>
          <label class="check-row"><input type="checkbox" id="consent-service"><span>我已阅读并同意 <button type="button" class="link-btn" data-info="service">《用户协议》</button> 与 <button type="button" class="link-btn" data-info="privacy">《隐私政策》</button></span></label>
          <label class="check-row"><input type="checkbox" id="consent-sensitive"><span><b>单独同意：</b>我同意平台为生成报告解读，处理我上传的体检报告与健康档案等敏感个人信息。</span></label>
          <button class="btn btn-primary btn-block" id="consentBtn" type="button" disabled>同意并开始</button>
          <p class="consent-foot">MVP 演示环境 · 不构成医疗建议</p>
        </div>
      </div>
    </div>`;
  }

  function bindConsent() {
    const cb1 = $('#consent-service');
    const cb2 = $('#consent-sensitive');
    const btn = $('#consentBtn');
    const update = () => {
      btn.disabled = !(cb1.checked && cb2.checked);
    };
    cb1.addEventListener('change', update);
    cb2.addEventListener('change', update);
    $$('[data-info]').forEach((el) => el.addEventListener('click', () => showInfoModal(el.dataset.info)));
    btn.addEventListener('click', async () => {
      if (!(cb1.checked && cb2.checked)) return;
      btn.disabled = true;
      btn.textContent = '正在进入…';
      try {
        if (!state.sessionId) {
          const created = await api('/sessions', { method: 'POST' });
          state.sessionId = created.session_id;
          localStorage.setItem('dj_session_id', state.sessionId);
        }
        state.session = await api(`/sessions/${state.sessionId}/consent`, {
          method: 'POST',
          json: { agreed: true, sensitive_consent: true, version: state.meta.consent_version },
        });
        await loadData();
        state.screen = 'home';
        state.tab = 'home';
        render();
      } catch (err) {
        toast(err.message);
        btn.disabled = false;
        btn.textContent = '同意并开始';
      }
    });
  }

  /* ---------------- Main layout & tabbar ---------------- */

  function tabbarTemplate() {
    const pending = state.reminders.filter((r) => r.status === 'pending');
    const overdue = pending.some((r) => r.overdue);
    const tabs = [
      ['home', '首页', 'home'],
      ['reports', '报告', 'file'],
      ['reminders', '提醒', 'bell'],
      ['profile', '我的', 'user'],
    ];
    return `<nav class="tabbar" aria-label="主导航">${tabs.map(([id, label, ic]) => `<button class="tab-item ${state.tab === id ? 'active' : ''}" data-tab="${id}" type="button">${icon(ic)}<span>${label}</span>${id === 'reminders' && pending.length ? `<span class="tab-badge ${overdue ? 'overdue' : ''}">${pending.length > 9 ? '9+' : pending.length}</span>` : ''}</button>`).join('')}</nav>`;
  }

  function mainTemplate() {
    let content = '';
    if (state.tab === 'reports') content = reportsTemplate();
    else if (state.tab === 'reminders') content = remindersTemplate();
    else if (state.tab === 'profile') content = profileTemplate();
    else content = homeTemplate();
    return `<div class="screen"><main class="screen-scroll" id="mainScroll">${content}</main>${tabbarTemplate()}</div>`;
  }

  function bindMain() {
    $$('.tab-item').forEach((btn) => btn.addEventListener('click', () => goTab(btn.dataset.tab)));
    if (state.tab === 'home') bindHome();
    else if (state.tab === 'reports') bindReports();
    else if (state.tab === 'reminders') bindReminders();
    else if (state.tab === 'profile') bindProfile();
  }

  /* ---------------- Home ---------------- */

  function homeTemplate() {
    const p = state.profile;
    const bmi = p ? calcBmi(p.height_cm, p.weight_kg) : null;
    const cat = bmiCategory(bmi);
    const profileCard = p
      ? `<div class="card">
          <div class="card-head"><h2>健康档案</h2><button class="text-btn" id="editProfileBtn" type="button">编辑</button></div>
          <div class="profile-strip">
            <div class="profile-cell"><span>基本信息</span><b>${esc(SEX_LABEL[p.sex] || '未填写')} · ${esc(p.age)}岁</b></div>
            <div class="profile-cell"><span>身高 / 体重</span><b>${fmtNum(p.height_cm)}cm / ${fmtNum(p.weight_kg)}kg</b></div>
            <div class="profile-cell"><span>BMI</span><b>${bmi ?? '—'} <small style="font-weight:500;color:var(--muted);font-size:10px">${cat.label}</small></b></div>
            <div class="profile-cell"><span>健康目标</span><b title="${esc(p.goal || '')}">${esc(p.goal || '未填写')}</b></div>
          </div>
        </div>`
      : `<div class="card prompt-card">
          <span class="prompt-icon">${icon('user')}</span>
          <div class="prompt-body"><b>先补全基础档案</b><p>性别、年龄、身高体重会影响参考区间、BMI 和行动建议。</p></div>
          <button class="btn btn-primary btn-sm" id="goProfileBtn" type="button">完善档案</button>
        </div>`;

    const samplesHtml = state.samples.map((s, i) => `
      <button class="sample-card" type="button" data-sample="${esc(s.id)}">
        <span class="sample-index">${pad2(i + 1)}</span>
        <span class="sample-body">
          <span class="sample-title" style="display:block">${esc(s.title)}</span>
          <span class="sample-subtitle" style="display:block">${esc(s.subtitle)}</span>
          <span class="sample-tags">${(s.tags || []).map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</span>
        </span>
        <span class="sample-arrow">${icon('arrowRight')}</span>
      </button>`).join('');

    const latestHtml = state.reports.length
      ? `<section class="section">
          <div class="section-head"><h2>最近报告</h2><button class="text-btn" id="viewAllReports" type="button">查看全部</button></div>
          <div id="recentReports">${reportCardTemplate(state.reports[0])}</div>
        </section>`
      : '';

    return `
      <header class="home-top">
        <div class="brand"><span class="brand-mark">${icon('logo')}</span><div><div class="brand-name">懂检</div><div class="brand-sub">体检报告解读助手</div></div></div>
        <span class="demo-pill">演示模式</span>
      </header>
      <section class="hero">
        <div class="hero-copy">
          <span class="hero-kicker">${icon('shield')} 健康管理 · 非诊断</span>
          <h1>看懂体检报告，<br>知道下一步做什么</h1>
          <p>把指标箭头翻译成人话，给出优先级、90 天行动清单和复查提醒。</p>
        </div>
        <div class="hero-art" aria-hidden="true">
          <div class="sheet">
            <div class="sheet-head"><span></span><span></span></div>
            <div class="sheet-row"><i class="dot mid"></i><b></b><em>↑</em></div>
            <div class="sheet-row"><i class="dot ok"></i><b></b><em>正常</em></div>
            <div class="sheet-row"><i class="dot high"></i><b></b><em>↑↑</em></div>
            <div class="sheet-foot">看懂 · 行动 · 复查</div>
          </div>
        </div>
      </section>
      <section class="section">${profileCard}</section>
      <section class="section">
        <div class="section-head"><h2>上传体检报告</h2><span class="section-note">照片 / PDF / TXT / JSON</span></div>
        <div class="card upload-card">
          <input type="file" id="fileInput" class="sr-only" accept="image/*,.pdf,.txt,.json,application/pdf,text/plain,application/json">
          <button class="upload-zone" id="uploadBtn" type="button">
            <span class="upload-icon">${icon('upload')}</span>
            <span class="upload-title">选择或拍摄体检报告</span>
            <span class="upload-desc">演示模式：图片 / PDF 会用内置示例替代 OCR；TXT / JSON 可真实解析指标</span>
          </button>
          <div class="upload-note">${icon('lock')} 健康信息属于敏感个人信息，仅用于本次解读，可随时删除</div>
        </div>
      </section>
      <section class="section">
        <div class="section-head"><h2>没有报告？先用示例体验</h2><span class="section-note">4 个典型场景</span></div>
        <div class="sample-list">${samplesHtml}</div>
      </section>
      ${latestHtml}
      <p class="muted" style="font-size:11px;text-align:center;margin-top:22px;line-height:1.6">演示环境 · 数据仅保存在服务端本地 SQLite · 不构成医疗建议</p>`;
  }

  function bindHome() {
    const edit = $('#editProfileBtn') || $('#goProfileBtn');
    if (edit) {
      edit.addEventListener('click', () => {
        state.afterProfileSave = 'home';
        goTab('profile');
      });
    }
    const fileInput = $('#fileInput');
    const uploadBtn = $('#uploadBtn');
    if (uploadBtn && fileInput) {
      uploadBtn.addEventListener('click', () => fileInput.click());
      fileInput.addEventListener('change', () => {
        const file = fileInput.files && fileInput.files[0];
        fileInput.value = '';
        if (file) handleFileUpload(file);
      });
    }
    $$('[data-sample]').forEach((btn) => btn.addEventListener('click', () => useSample(btn.dataset.sample)));
    const viewAll = $('#viewAllReports');
    if (viewAll) viewAll.addEventListener('click', () => goTab('reports'));
    const recent = $('#recentReports');
    if (recent) bindReportCards(recent);
  }

  function ensureProfileOrPrompt() {
    if (state.profile) return true;
    toast('请先完善健康档案');
    state.afterProfileSave = 'home';
    state.tab = 'profile';
    state.screen = 'profile';
    render();
    return false;
  }

  async function handleFileUpload(file) {
    if (!ensureProfileOrPrompt()) return;
    showLoading('正在读取报告…');
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api('/reports/upload', { method: 'POST', body: fd });
      state.currentReport = res.report;
      state.qaMessages = [];
      hideLoading();
      state.screen = 'review';
      render();
      toast(res.report.extraction_mode === 'demo_fallback' ? '演示模式：已用内置示例报告替代 OCR' : '报告已解析，请核对指标');
    } catch (err) {
      hideLoading();
      toast(err.message);
    }
  }

  async function useSample(sampleId) {
    const sample = state.samples.find((s) => s.id === sampleId);
    if (!sample) return;
    showLoading('正在加载示例报告…');
    try {
      let autoProfile = false;
      if (!state.profile) {
        const res = await api('/profile', { method: 'PUT', json: sample.profile });
        state.profile = res.profile;
        autoProfile = true;
      }
      const res = await api('/reports/demo', { method: 'POST', json: { sample_id: sampleId } });
      state.currentReport = res.report;
      state.qaMessages = [];
      await loadData();
      hideLoading();
      state.screen = 'review';
      render();
      toast(autoProfile ? '已载入示例档案（可在「我的」修改），请核对指标' : '示例报告已生成，请核对指标');
    } catch (err) {
      hideLoading();
      toast(err.message);
    }
  }

  function reportCardTemplate(r) {
    const analyzed = r.status === 'analyzed';
    const badge = analyzed && r.risk_label
      ? `<span class="risk-tag risk-${esc(r.risk_level || 'low')}">${esc(r.risk_label)}</span>`
      : '<span class="status-chip badge-draft">待核对</span>';
    const counts = r.counts
      ? `<div class="report-counts"><span class="count-chip high">高关注 ${r.counts.high}</span><span class="count-chip medium">中关注 ${r.counts.medium}</span><span class="count-chip">低关注 ${r.counts.low}</span></div>`
      : `<div class="report-counts"><span class="count-chip">共 ${r.indicator_count} 项指标 · 待核对确认</span></div>`;
    return `<article class="report-card" data-report-id="${esc(r.id)}" role="button" tabindex="0">
      <div class="report-top">
        <div>
          <div class="report-title">${esc(r.exam_type)}</div>
          <div class="report-meta">${esc(r.report_date)}${r.filename ? ' · ' + esc(r.filename) : ''}</div>
        </div>
        ${badge}
      </div>
      ${counts}
      ${r.summary_excerpt ? `<div class="report-excerpt">${esc(r.summary_excerpt)}</div>` : ''}
      <div class="report-actions">
        <span class="open-link">${analyzed ? '查看解读' : '继续核对'} ${icon('arrowRight')}</span>
        <button class="trash-btn" type="button" data-delete-report="${esc(r.id)}" aria-label="删除报告">${icon('trash')}</button>
      </div>
    </article>`;
  }

  function bindReportCards(container) {
    $$('.report-card', container).forEach((card) => {
      card.addEventListener('click', (e) => {
        if (e.target.closest('[data-delete-report]')) return;
        openReport(card.dataset.reportId);
      });
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openReport(card.dataset.reportId);
        }
      });
    });
    $$('[data-delete-report]', container).forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        confirmDeleteReport(btn.dataset.deleteReport);
      });
    });
  }

  function confirmDeleteReport(id) {
    showConfirm({
      title: '删除这份报告？',
      message: '报告、解读和关联的复查提醒会一并删除，且无法恢复。',
      confirmText: '删除',
      danger: true,
      onConfirm: async () => {
        try {
          await api(`/reports/${id}`, { method: 'DELETE' });
          if (state.currentReport && state.currentReport.id === id) {
            state.currentReport = null;
            state.trends = [];
            state.qaMessages = [];
          }
          await loadData();
          if (state.screen === 'result' || state.screen === 'review') {
            state.screen = 'reports';
            state.tab = 'reports';
          }
          render();
          toast('报告已删除');
        } catch (err) {
          toast(err.message);
        }
      },
    });
  }

  async function openReport(id) {
    showLoading('加载报告中…');
    try {
      const res = await api(`/reports/${id}`);
      if (res.report.status === 'analyzed' && res.report.analysis) {
        state.currentReport = res.report;
        state.qaMessages = [];
        try {
          state.trends = (await api(`/reports/${id}/trends`)).series || [];
        } catch (_) {
          state.trends = [];
        }
        hideLoading();
        state.screen = 'result';
        render();
      } else {
        state.currentReport = res.report;
        hideLoading();
        state.screen = 'review';
        render();
      }
    } catch (err) {
      hideLoading();
      toast(err.message);
    }
  }

  /* ---------------- Reports tab ---------------- */

  function reportsTemplate() {
    if (!state.reports.length) {
      return `<div class="page-head"><h1>我的报告</h1><p>报告生成后可随时回来查看解读与复查建议</p></div>
        <div class="empty-state"><div class="empty-ic">${icon('file')}</div><b>还没有报告</b><p>回到首页上传报告，或先用示例报告走一遍完整流程。</p><button class="btn btn-primary btn-sm" id="emptyUploadBtn" type="button">去上传报告</button></div>`;
    }
    return `<div class="page-head"><h1>我的报告</h1><p>共 ${state.reports.length} 份 · 点击查看解读或继续核对</p></div>
      <div class="report-list" id="reportList">${state.reports.map((r) => reportCardTemplate(r)).join('')}</div>`;
  }

  function bindReports() {
    const list = $('#reportList');
    if (list) bindReportCards(list);
    const emptyBtn = $('#emptyUploadBtn');
    if (emptyBtn) emptyBtn.addEventListener('click', () => goTab('home'));
  }

  /* ---------------- Reminders tab ---------------- */

  function remindersTemplate() {
    if (!state.reminders.length) {
      return `<div class="page-head"><h1>复查提醒</h1><p>解读生成后，会自动按建议时间创建复查提醒</p></div>
        <div class="empty-state"><div class="empty-ic">${icon('bell')}</div><b>还没有复查提醒</b><p>先上传体检报告并生成解读，这里会自动出现需要复查的项目和时间。</p><button class="btn btn-primary btn-sm" id="emptyReminderBtn" type="button">去上传报告</button></div>`;
    }
    const rows = state.reminders.map((r) => {
      const status = r.status === 'done' ? 'done' : r.overdue ? 'overdue' : '';
      const chip = r.status === 'done'
        ? '<span class="status-chip done">已完成</span>'
        : r.overdue
          ? '<span class="status-chip overdue">已到期</span>'
          : `<span class="status-chip pending">${r.days_until === 0 ? '今天' : `还有 ${r.days_until} 天`}</span>`;
      return `<article class="reminder-card ${status}">
        <div class="reminder-top"><div class="reminder-title">${esc(r.title)}</div>${chip}</div>
        <div class="reminder-meta"><span>${icon('stethoscope')} ${esc(r.department || '全科')}</span><span>${icon('clock')} ${esc(r.due_date)}</span></div>
        <div class="reminder-window">${esc(r.window_text || '')}</div>
        <div class="reminder-actions">
          ${r.status === 'pending' ? `<button class="btn btn-primary btn-sm" type="button" data-reminder-done="${esc(r.id)}">${icon('check')} 标记已完成</button>` : ''}
          <button class="btn btn-ghost btn-sm" type="button" data-open-report="${esc(r.report_id)}">查看对应报告</button>
          <span class="section-note" style="margin-left:auto">${esc(r.exam_type || '')}${r.report_date ? ' · ' + esc(r.report_date) : ''}</span>
        </div>
      </article>`;
    }).join('');
    return `<div class="page-head"><h1>复查提醒</h1><p>共 ${state.reminders.length} 条 · 按报告建议时间自动生成，可标记完成</p></div>
      <div class="reminder-list">${rows}</div>
      <p class="muted" style="font-size:11px;text-align:center;margin-top:16px">接入微信订阅消息后，可在到期前主动提醒（骨架未接）</p>`;
  }

  function bindReminders() {
    const emptyBtn = $('#emptyReminderBtn');
    if (emptyBtn) emptyBtn.addEventListener('click', () => goTab('home'));
    $$('[data-reminder-done]').forEach((btn) => btn.addEventListener('click', async () => {
      try {
        await api(`/reminders/${btn.dataset.reminderDone}/done`, { method: 'POST' });
        await loadData();
        render();
        toast('已标记为完成');
      } catch (err) {
        toast(err.message);
      }
    }));
    $$('[data-open-report]').forEach((btn) => btn.addEventListener('click', () => openReport(btn.dataset.openReport)));
  }

  /* ---------------- Profile tab ---------------- */

  function profileTemplate() {
    const p = state.profile || {
      sex: 'male', age: '', height_cm: '', weight_kg: '', is_pregnant: false,
      chronic_conditions: [], medications: [], symptoms: [], exercise: '', goal: '',
    };
    const chronicOptions = Array.from(new Set([...CHRONIC_PRESET, ...(p.chronic_conditions || [])]));
    const exerciseOptions = Array.from(new Set([...EXERCISE_PRESET, ...(p.exercise ? [p.exercise] : [])]));
    const symptoms = (state.meta && state.meta.emergency_symptoms) || [];
    const sexOptions = ['male', 'female', 'other'].map((s) => `<label class="seg-option"><input type="radio" name="sex" value="${s}" ${p.sex === s ? 'checked' : ''}><span>${SEX_LABEL[s]}</span></label>`).join('');
    const chronicHtml = chronicOptions.map((c) => `<label class="check-chip"><input type="checkbox" name="chronic" value="${esc(c)}" ${(p.chronic_conditions || []).includes(c) ? 'checked' : ''}><span>${esc(c)}</span></label>`).join('');
    const symptomHtml = symptoms.map((s) => `<label class="check-chip symptom"><input type="checkbox" name="symptom" value="${esc(s)}" ${(p.symptoms || []).includes(s) ? 'checked' : ''}><span>${esc(s)}</span></label>`).join('');
    const exerciseHtml = exerciseOptions.map((e) => `<label class="seg-option"><input type="radio" name="exercise" value="${esc(e)}" ${p.exercise === e ? 'checked' : ''}><span>${esc(e)}</span></label>`).join('');

    return `<div class="page-head"><h1>健康档案</h1><p>档案越完整，指标区间与行动建议越贴合你</p></div>
      <form id="profileForm" novalidate>
        <section class="card form-card">
          <div class="field">
            <div class="field-label">性别</div>
            <div class="seg-group">${sexOptions}</div>
          </div>
          <div class="form-grid">
            <div class="field"><label class="field-label" for="profAge">年龄</label><input class="input" id="profAge" type="number" inputmode="numeric" min="12" max="110" value="${esc(p.age ?? '')}" placeholder="岁"></div>
            <div class="field"><label class="field-label" for="profHeight">身高</label><input class="input" id="profHeight" type="number" inputmode="decimal" min="80" max="250" value="${esc(p.height_cm ?? '')}" placeholder="cm"></div>
            <div class="field"><label class="field-label" for="profWeight">体重</label><input class="input" id="profWeight" type="number" inputmode="decimal" min="20" max="300" value="${esc(p.weight_kg ?? '')}" placeholder="kg"></div>
          </div>
          <div class="bmi-box" id="bmiBox">${bmiPreviewHtml(p.height_cm, p.weight_kg)}</div>
          <div class="field" id="pregnancyField" ${p.sex === 'female' ? '' : 'hidden'} style="margin-top:14px">
            <label class="check-row" style="margin-bottom:0"><input type="checkbox" id="profPregnant" ${p.is_pregnant ? 'checked' : ''}><span>目前处于孕期（孕期指标与建议以产科医生为准）</span></label>
          </div>
        </section>
        <section class="card form-card">
          <div class="field">
            <div class="field-label">慢病情况 <span class="field-hint">可多选</span></div>
            <div class="chip-group">${chronicHtml}</div>
          </div>
          <div class="field">
            <div class="field-label">当前症状 <span class="field-hint">如出现急症请立即就医</span></div>
            <div class="chip-group">${symptomHtml}</div>
            <p class="field-hint" style="margin-top:7px">勾选胸痛、呼吸困难等急症症状时，报告会优先给出立即就医提示。</p>
          </div>
          <div class="field">
            <div class="field-label">运动频率</div>
            <div class="seg-group">${exerciseHtml}</div>
          </div>
          <div class="field">
            <label class="field-label" for="profMeds">在用药物 <span class="field-hint">选填，用顿号或逗号分隔</span></label>
            <input class="input" id="profMeds" type="text" value="${esc((p.medications || []).join('、'))}" placeholder="如：降压药、二甲双胍">
          </div>
          <div class="field">
            <label class="field-label" for="profGoal">健康目标 <span class="field-hint">选填</span></label>
            <input class="input" id="profGoal" type="text" maxlength="120" value="${esc(p.goal || '')}" placeholder="如：改善血脂、减重 3 kg">
          </div>
        </section>
        <button class="btn btn-primary btn-block" type="submit" id="saveProfileBtn">保存健康档案</button>
      </form>
      <section class="card danger-zone" style="margin-top:18px">
        <h2>数据与隐私</h2>
        <p>当前演示环境的数据保存在服务端本地 SQLite。生产环境需启用加密存储、访问审计与留存期限策略。</p>
        <button class="btn btn-ghost-danger btn-sm" id="deleteAllBtn" type="button">${icon('trash')} 删除我的全部数据</button>
      </section>`;
  }

  function bindProfile() {
    const form = $('#profileForm');
    if (!form) return;
    const pregnancyField = $('#pregnancyField');
    const bmiBox = $('#bmiBox');
    const updateBmi = () => {
      if (bmiBox) {
        bmiBox.innerHTML = bmiPreviewHtml($('#profHeight').value, $('#profWeight').value);
      }
    };
    [
      ...$$('input[name="sex"]', form),
    ].forEach((radio) => radio.addEventListener('change', () => {
      pregnancyField.hidden = form.querySelector('input[name="sex"]:checked')?.value !== 'female';
    }));
    $('#profHeight').addEventListener('input', updateBmi);
    $('#profWeight').addEventListener('input', updateBmi);
    form.addEventListener('submit', saveProfile);
    const deleteAll = $('#deleteAllBtn');
    if (deleteAll) deleteAll.addEventListener('click', () => {
      showConfirm({
        title: '删除我的全部数据？',
        message: '当前会话的健康档案、全部报告、解读、问答记录与复查提醒都会被永久删除，且无法恢复。',
        confirmText: '全部删除',
        danger: true,
        onConfirm: async () => {
          try {
            if (state.sessionId) await api(`/sessions/${state.sessionId}`, { method: 'DELETE' });
          } catch (_) {
            // 即使服务端会话不存在也继续清理本地状态
          }
          localStorage.removeItem('dj_session_id');
          state.sessionId = null;
          state.session = null;
          state.profile = null;
          state.reports = [];
          state.reminders = [];
          state.currentReport = null;
          state.trends = [];
          state.qaMessages = [];
          state.screen = 'consent';
          state.tab = 'home';
          render();
          toast('已删除全部数据');
        },
      });
    });
  }

  async function saveProfile(e) {
    e.preventDefault();
    const form = $('#profileForm');
    const sex = form.querySelector('input[name="sex"]:checked')?.value || 'male';
    const age = parseInt($('#profAge').value, 10);
    const height = parseFloat($('#profHeight').value);
    const weight = parseFloat($('#profWeight').value);
    if (!age || age < 12 || age > 110) {
      toast('请填写 12–110 之间的年龄');
      $('#profAge').focus();
      return;
    }
    if (!height || height < 80 || height > 250) {
      toast('请填写有效的身高（cm）');
      $('#profHeight').focus();
      return;
    }
    if (!weight || weight < 20 || weight > 300) {
      toast('请填写有效的体重（kg）');
      $('#profWeight').focus();
      return;
    }
    const isPregnant = sex === 'female' && !!($('#profPregnant') && $('#profPregnant').checked);
    const chronic = $$('input[name="chronic"]:checked', form).map((i) => i.value);
    const symptoms = $$('input[name="symptom"]:checked', form).map((i) => i.value);
    const exercise = form.querySelector('input[name="exercise"]:checked')?.value || '';
    const medsRaw = $('#profMeds').value || '';
    const medications = medsRaw.split(/[,，、;；\n]/).map((s) => s.trim()).filter(Boolean);
    const goal = ($('#profGoal').value || '').trim();
    const payload = {
      sex, age, height_cm: height, weight_kg: weight, is_pregnant: isPregnant,
      chronic_conditions: chronic, medications, symptoms, exercise, goal,
    };
    try {
      const res = await api('/profile', { method: 'PUT', json: payload });
      state.profile = res.profile;
      toast('健康档案已保存');
      const dest = state.afterProfileSave;
      state.afterProfileSave = null;
      if (dest) goTab(dest);
      else render();
    } catch (err) {
      toast(err.message);
    }
  }

  /* ---------------- Review ---------------- */

  function indicatorRowTemplate(ind) {
    const flag = ind.abnormal || 'unknown';
    const cls = flag === 'high' ? 'is-high' : flag === 'low' ? 'is-low' : flag === 'positive' ? 'is-high' : flag === 'note' ? 'is-note' : '';
    const isNumeric = ind.value !== null && ind.value !== undefined;
    const lowConf = ind.confidence !== undefined && ind.confidence < 0.92;
    const inputHtml = isNumeric
      ? `<input class="ind-input" type="text" inputmode="decimal" value="${esc(fmtNum(ind.value))}" aria-label="${esc(ind.name)}数值">`
      : `<input class="ind-input wide" type="text" value="${esc(ind.value_text || '')}" aria-label="${esc(ind.name)}结果">`;
    const raw = ind.raw_name && ind.raw_name !== ind.name ? `<span class="ind-raw">报告原名：${esc(ind.raw_name)}</span>` : '';
    return `<div class="ind-row ${cls}" data-id="${esc(ind.id)}" data-kind="${isNumeric ? 'number' : 'text'}">
      <div class="ind-main">
        <div class="ind-name">${esc(ind.name)}${raw}</div>
        <span class="flag-chip flag-${esc(flag)}">${esc(FLAG_LABEL[flag] || flag)}</span>
      </div>
      <div class="ind-inputs">
        ${inputHtml}
        ${ind.unit ? `<span class="ind-unit">${esc(ind.unit)}</span>` : ''}
        <span class="ind-ref">${ind.ref_text ? `参考 ${esc(ind.ref_text)}` : ''}</span>
        ${lowConf ? '<span class="low-conf">建议核对</span>' : ''}
      </div>
    </div>`;
  }

  function reviewTemplate() {
    const report = state.currentReport;
    if (!report) return '';
    const modeBanner = report.extraction_mode !== 'demo_sample'
      ? `<div class="notice ${report.extraction_mode === 'demo_fallback' ? 'notice-warn' : 'notice-info'}">${icon(report.extraction_mode === 'demo_fallback' ? 'info' : 'spark')}<div>${esc(report.extraction_note || '')}</div></div>`
      : '';
    const rows = report.indicators.map(indicatorRowTemplate).join('');
    return `<div class="screen">
      <header class="topbar">
        <button class="icon-btn" id="backFromReview" type="button" aria-label="返回">${icon('arrowLeft')}</button>
        <div class="topbar-title">核对报告指标</div>
        <span class="topbar-spacer"></span>
      </header>
      <main class="screen-scroll" id="mainScroll">
        <div class="page-head compact">
          <h1>${esc(report.exam_type)}</h1>
          <p>报告日期 ${esc(report.report_date)} · 共 ${report.indicators.length} 项</p>
        </div>
        <div class="notice notice-info">${icon('info')}<div>请核对指标名称、数值与单位；AI 解读将基于你确认后的数据生成。可直接修改看不清或错误的数值。</div></div>
        ${modeBanner}
        <div class="ind-list" id="indList">${rows}</div>
      </main>
      <footer class="bottom-bar">
        <button class="btn btn-primary btn-block" id="confirmAnalyze" type="button">${icon('spark')} 确认无误，生成解读</button>
        <p class="bottom-hint">生成内容仅作健康管理参考，不构成诊断或用药建议</p>
      </footer>
    </div>`;
  }

  function bindReview() {
    const back = $('#backFromReview');
    if (back) back.addEventListener('click', () => goTab('reports'));
    const btn = $('#confirmAnalyze');
    if (!btn) return;
    btn.addEventListener('click', async () => {
      const rows = $$('.ind-row');
      const items = [];
      for (const row of rows) {
        const input = $('.ind-input', row);
        const raw = input.value.trim();
        if (row.dataset.kind === 'number') {
          const num = Number(raw);
          if (raw === '' || Number.isNaN(num)) {
            input.classList.add('input-error');
            input.focus();
            toast('请检查并填写有效的数值');
            return;
          }
          items.push({ id: row.dataset.id, value: num, confirmed: true });
        } else {
          if (!raw) {
            input.classList.add('input-error');
            input.focus();
            toast('请填写该项结果描述');
            return;
          }
          items.push({ id: row.dataset.id, value_text: raw, confirmed: true });
        }
      }
      if (!items.length) return;
      showLoading('正在生成解读与行动计划…');
      try {
        await sleep(180);
        await api(`/reports/${state.currentReport.id}/review`, { method: 'PATCH', json: { items } });
        const res = await api(`/reports/${state.currentReport.id}/analyze`, { method: 'POST' });
        state.currentReport = res.report;
        state.qaMessages = [];
        try {
          state.trends = (await api(`/reports/${state.currentReport.id}/trends`)).series || [];
        } catch (_) {
          state.trends = [];
        }
        await loadData();
        hideLoading();
        state.screen = 'result';
        render();
        toast('解读已生成');
      } catch (err) {
        hideLoading();
        toast(err.message);
      }
    });
  }

  /* ---------------- Result ---------------- */

  function riskHeadline(analysis) {
    if (analysis.emergency) return '存在需要立即重视的提示，请优先就医';
    if (analysis.risk_level === 'high') return '有需要尽快就医评估的异常，请别忽视';
    if (analysis.risk_level === 'medium') return '有几项指标需要关注，按计划调整与复查';
    return '整体情况较稳，继续保持好习惯';
  }

  function findingCardTemplate(f) {
    const trendHtml = f.trend
      ? `<span class="trend-chip">较 ${esc(f.trend.previous_date)} ${f.trend.direction === 'up' ? '↑' : f.trend.direction === 'down' ? '↓' : '→'} ${fmtNum(Math.abs(f.trend.delta))}</span>`
      : '';
    const refText = f.ref_text ? `<small>参考 ${esc(f.ref_text)}</small>` : '';
    const metaParts = [];
    if (trendHtml) metaParts.push(trendHtml);
    if (f.department) metaParts.push(`<span>${icon('stethoscope')} ${esc(f.department)}</span>`);
    return `<article class="finding-card risk-${esc(f.risk)}">
      <div class="finding-head">
        <span class="risk-tag risk-${esc(f.risk)}">${esc(f.risk_label)}</span>
        <span class="finding-value">${esc(f.value_display)}${refText}</span>
      </div>
      <h3>${esc(f.title)}</h3>
      ${metaParts.length ? `<div class="finding-meta">${metaParts.join('')}</div>` : ''}
      <p class="finding-exp">${esc(f.explanation)}</p>
      <div class="finding-advice"><span>建议</span><p>${esc(f.next_action)}</p></div>
      ${f.recheck ? `<div class="finding-recheck">${icon('clock')} 复查建议：${esc(f.recheck)}</div>` : ''}
    </article>`;
  }

  function sparklineSvg(points) {
    const w = 280;
    const h = 88;
    const padX = 34;
    const top = 26;
    const bottom = 22;
    const n = points.length;
    const values = points.map((p) => Number(p.value));
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || Math.max(Math.abs(max), 1);
    const low = min - span * 0.28;
    const high = max + span * 0.28;
    const innerH = h - top - bottom;
    const coords = points.map((p, i) => ({
      x: n === 1 ? w / 2 : padX + (i * (w - 2 * padX)) / (n - 1),
      y: top + (1 - (Number(p.value) - low) / (high - low)) * innerH,
      value: Number(p.value),
    }));
    const line = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
    const dots = coords.map((c, i) => {
      const anchor = i === 0 ? 'start' : i === coords.length - 1 ? 'end' : 'middle';
      return `<circle class="spark-dot" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="3.5" /><text class="spark-val" x="${c.x.toFixed(1)}" y="${(c.y - 9).toFixed(1)}" text-anchor="${anchor}">${fmtNum(c.value)}</text>`;
    }).join('');
    return `<svg class="spark" viewBox="0 0 ${w} ${h}" role="img" aria-label="指标趋势折线图"><polyline class="spark-line" points="${line}" />${dots}</svg>`;
  }

  function trendChartTemplate(s) {
    const pts = s.points || [];
    const latest = pts[pts.length - 1];
    const first = pts[0];
    const delta = Number(latest.value) - Number(first.value);
    const word = delta > 0 ? '上升' : delta < 0 ? '下降' : '持平';
    return `<div class="trend-item">
      <div class="trend-top"><b>${esc(s.name)}</b><span>${fmtNum(latest.value)} ${esc(s.unit || '')}</span></div>
      <div class="trend-delta">较 ${esc(first.report_date)} ${word} ${fmtNum(Math.abs(delta))} ${esc(s.unit || '')}</div>
      ${sparklineSvg(pts)}
      <div class="trend-dates"><span>${esc(first.report_date)}</span><span>${esc(latest.report_date)}</span></div>
    </div>`;
  }

  function trendSectionTemplate() {
    const series = (state.trends || []).filter((s) => s.points && s.points.length >= 2);
    if (!series.length) return '';
    const findingCodes = new Set(((state.currentReport && state.currentReport.analysis && state.currentReport.analysis.findings) || []).map((f) => f.code));
    const prioritized = series.slice().sort((a, b) => {
      const pa = findingCodes.has(a.code) ? 0 : 1;
      const pb = findingCodes.has(b.code) ? 0 : 1;
      if (pa !== pb) return pa - pb;
      return b.points.length - a.points.length;
    }).slice(0, 6);
    return `<div class="card trend-card">
      <div class="card-head"><h2>指标趋势</h2><span class="section-note">跨报告对比</span></div>
      <div class="trend-grid">${prioritized.map(trendChartTemplate).join('')}</div>
    </div>`;
  }

  function planTemplate(a, report) {
    const plan = a.plan || {};
    const focus = plan.focus || [];
    const followups = plan.followups || [];
    const today = todayISO();
    const focusHtml = focus.map((item, idx) => `<article class="focus-item">
      <span class="focus-num">${idx + 1}</span>
      <div class="focus-body">
        <h3>${esc(item.title)}</h3>
        <p class="focus-reason">${esc(item.reason || '')}</p>
        <ul class="focus-actions">${(item.actions || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
        <div class="focus-target">${icon('check')} 目标：${esc(item.target || '')}</div>
      </div>
    </article>`).join('');
    const timeline = followups.map((f) => {
      const due = addDays(report.report_date, f.days || 0);
      const overdue = due < today;
      return `<div class="timeline-item ${overdue ? 'overdue' : ''}">
        <span class="timeline-dot"></span>
        <div class="timeline-body">
          <div class="timeline-top"><b>${esc(f.title)}</b><span>${overdue ? '已到期 · ' : ''}${esc(due)}</span></div>
          <div class="timeline-meta">${esc(f.window || '')} · ${esc(f.department || '全科')}</div>
        </div>
      </div>`;
    }).join('');
    return `<div class="section-title-row"><h2>90 天行动清单</h2><span>先抓重点，不贪多</span></div>
      <div class="plan-focus">${focusHtml}</div>
      <div class="habit-grid">
        <div class="habit-card"><div class="habit-head">${icon('leaf')} 怎么吃</div><ul class="habit-list">${(plan.diet || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <div class="habit-card"><div class="habit-head">${icon('activity')} 怎么动</div><ul class="habit-list">${(plan.exercise || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <div class="habit-card"><div class="habit-head">${icon('chart')} 怎么监测</div><ul class="habit-list">${(plan.monitoring || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
      </div>
      ${timeline ? `<div class="timeline"><h3>${icon('clock')} 复查时间表</h3>${timeline}</div>` : ''}`;
  }

  function doctorTemplate(a) {
    const text = (a.doctor_summary && a.doctor_summary.text) || '';
    return `<div class="card doctor-card">
      <div class="card-head"><h2>就诊摘要</h2><button class="chip-btn" id="copyDoctorBtn" type="button">${icon('copy')} 复制摘要</button></div>
      <p class="section-desc">复诊时直接给医生看，或复制到微信 / 备忘录。</p>
      <pre class="doctor-text" id="doctorText">${esc(text)}</pre>
    </div>`;
  }

  function qaBubbleTemplate(msg) {
    if (msg.role === 'user') return `<div class="qa-bubble user">${esc(msg.text)}</div>`;
    const classes = ['qa-bubble', 'assistant'];
    if (msg.refused) classes.push('refused');
    if (msg.emergency) classes.push('emergency');
    let tag = '';
    if (msg.emergency) tag = '<span class="qa-tag">急症提示</span><br>';
    else if (msg.refused) tag = '<span class="qa-tag">安全拒答 · 建议面诊</span><br>';
    return `<div class="${classes.join(' ')}">${tag}${esc(msg.text)}</div>`;
  }

  function qaTemplate(a) {
    const chips = QUICK_QUESTIONS.map((q) => `<button type="button" class="chip" data-question="${esc(q)}">${esc(q)}</button>`).join('');
    return `<div class="card qa-card">
      <div class="card-head"><h2>围绕这份报告问一句</h2><span class="section-note">仅基于报告回答</span></div>
      <div class="qa-chips">${chips}</div>
      <div class="qa-thread" id="qaThread">${state.qaMessages.map(qaBubbleTemplate).join('')}</div>
      <form class="qa-form" id="qaForm">
        <input type="text" id="qaInput" maxlength="300" placeholder="例如：尿酸高要注意什么？" autocomplete="off" aria-label="输入问题">
        <button type="submit" class="send-btn" aria-label="发送">${icon('send')}</button>
      </form>
      <p class="qa-footnote">不能替代医生诊断；涉及用药、停药等问题会拒绝回答并建议面诊；如遇急症请立即就医或拨打 120。</p>
    </div>`;
  }

  function resultTemplate() {
    const report = state.currentReport;
    const a = report.analysis;
    const findings = a.findings || [];
    const primary = findings.filter((f) => f.risk !== 'low');
    const lowFindings = findings.filter((f) => f.risk === 'low');
    const notes = (a.special_notes || []).map((n) => `<div class="notice notice-warn">${icon('info')}<div>${esc(n)}</div></div>`).join('');
    const emergencyHtml = a.emergency
      ? `<div class="emergency-banner">${icon('alert')}<div><strong>紧急提示</strong><p>${esc(a.emergency_message || '')}</p></div></div>`
      : '';
    const primaryHtml = primary.length
      ? primary.map(findingCardTemplate).join('')
      : `<div class="card empty-card"><span class="icon">${icon('check')}</span><div><b>未见需要优先处理的异常</b><p>继续保持好习惯，按年度体检复查。</p></div></div>`;
    const lowHtml = lowFindings.length
      ? `<details class="low-details"><summary>低关注 / 随访提示（${lowFindings.length} 项）</summary><div class="low-list">${lowFindings.map(findingCardTemplate).join('')}</div></details>`
      : '';

    return `<div class="screen result-screen">
      <header class="topbar">
        <button class="icon-btn" id="backFromResult" type="button" aria-label="返回报告列表">${icon('arrowLeft')}</button>
        <div class="topbar-title">解读报告</div>
        <button class="text-btn" id="goHomeBtn" type="button">首页</button>
      </header>
      <main class="screen-scroll" id="mainScroll">
        <section class="risk-hero risk-${esc(a.risk_level)}">
          ${emergencyHtml}
          <div class="risk-top">
            <span class="risk-pill risk-${esc(a.risk_level)}">${esc(a.risk_label)}</span>
            <span class="risk-date">${esc(report.report_date)}</span>
          </div>
          <h1>${esc(report.exam_type)}</h1>
          <p class="risk-summary-line">${esc(riskHeadline(a))}</p>
          <div class="risk-stats">
            <div><b>${report.indicator_count}</b><span>梳理指标</span></div>
            <div><b>${a.counts.total}</b><span>需关注项</span></div>
            <div><b>${a.counts.high}</b><span>建议尽快就医</span></div>
          </div>
          ${a.previous_report_date ? `<div class="compare-chip">${icon('trend')} 已对比 ${esc(a.previous_report_date)} 的报告</div>` : ''}
        </section>

        <nav class="section-nav" aria-label="页面导航">
          <button type="button" data-nav="sec-summary" class="active">结论</button>
          <button type="button" data-nav="sec-findings">异常解读</button>
          <button type="button" data-nav="sec-plan">90 天行动</button>
          <button type="button" data-nav="sec-doctor">就诊摘要</button>
          <button type="button" data-nav="sec-qa">问一问</button>
        </nav>

        ${notes ? `<div class="special-notes">${notes}</div>` : ''}

        <section id="sec-summary" class="content-section">
          <div class="card summary-card">
            <div class="card-head"><h2>先看结论</h2><span class="ai-chip">AI 辅助 · 仅供参考</span></div>
            <p class="summary-text">${esc(a.summary)}</p>
            <div class="meta-line">${icon('shield')} 生成方式：${a.generation_mode === 'rules_template' ? '规则引擎 + 模板' : esc(a.generation_mode)} · ${esc(a.ai_label)}</div>
            <details class="sources"><summary>查看参考来源与说明</summary><ul>${(a.sources || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ul></details>
          </div>
        </section>

        <section id="sec-findings" class="content-section">
          <div class="section-title-row"><h2>异常项解读</h2><span>${findings.length} 项提示</span></div>
          ${primaryHtml}
          ${lowHtml}
          <div class="trend-wrap" id="trendWrap">${trendSectionTemplate()}</div>
        </section>

        <section id="sec-plan" class="content-section">
          ${planTemplate(a, report)}
        </section>

        <section id="sec-doctor" class="content-section">
          ${doctorTemplate(a)}
        </section>

        <section id="sec-qa" class="content-section">
          ${qaTemplate(a)}
        </section>

        <footer class="result-footer">
          <p>${esc(a.disclaimer)}</p>
          <p>${esc(a.ai_label)} · 数据仅用于本次健康管理，可随时删除</p>
          <button class="btn btn-ghost-danger btn-sm" id="deleteReportBtn" type="button">${icon('trash')} 删除这份报告</button>
        </footer>
      </main>
    </div>`;
  }

  function bindResult() {
    const back = $('#backFromResult');
    if (back) back.addEventListener('click', () => goTab('reports'));
    const homeBtn = $('#goHomeBtn');
    if (homeBtn) homeBtn.addEventListener('click', () => goTab('home'));

    $$('[data-nav]').forEach((btn) => btn.addEventListener('click', () => {
      $$('[data-nav]').forEach((b) => b.classList.toggle('active', b === btn));
      const scroller = $('#mainScroll');
      const target = document.getElementById(btn.dataset.nav);
      if (scroller && target) {
        const delta = target.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop - 52;
        scroller.scrollTo({ top: Math.max(delta, 0), behavior: 'smooth' });
      }
    }));

    const copyBtn = $('#copyDoctorBtn');
    if (copyBtn) {
      copyBtn.addEventListener('click', async () => {
        const text = (state.currentReport.analysis.doctor_summary || {}).text || '';
        await copyText(text);
        copyBtn.innerHTML = `${icon('check')} 已复制`;
        setTimeout(() => {
          if (copyBtn.isConnected) copyBtn.innerHTML = `${icon('copy')} 复制摘要`;
        }, 1800);
      });
    }

    const deleteBtn = $('#deleteReportBtn');
    if (deleteBtn) {
      deleteBtn.addEventListener('click', () => {
        const id = state.currentReport && state.currentReport.id;
        if (!id) return;
        showConfirm({
          title: '删除这份报告？',
          message: '报告、解读、问答记录与关联复查提醒会一并删除，且无法恢复。',
          confirmText: '删除',
          danger: true,
          onConfirm: async () => {
            try {
              await api(`/reports/${id}`, { method: 'DELETE' });
              state.currentReport = null;
              state.trends = [];
              state.qaMessages = [];
              await loadData();
              goTab('reports');
              toast('报告已删除');
            } catch (err) {
              toast(err.message);
            }
          },
        });
      });
    }

    const qaForm = $('#qaForm');
    if (qaForm) {
      qaForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const input = $('#qaInput');
        const q = input.value.trim();
        if (!q) return;
        askQuestion(q);
      });
    }
    $$('[data-question]').forEach((btn) => btn.addEventListener('click', () => askQuestion(btn.dataset.question)));
  }

  async function askQuestion(question) {
    const q = (question || '').trim();
    if (!q || state.qaBusy || !state.currentReport) return;
    state.qaBusy = true;
    const thread = $('#qaThread');
    const input = $('#qaInput');
    const sendBtn = $('.send-btn');
    if (thread) {
      thread.insertAdjacentHTML('beforeend', qaBubbleTemplate({ role: 'user', text: q }));
      thread.insertAdjacentHTML('beforeend', '<div class="qa-bubble assistant pending" id="qaPending"><span class="typing"><i></i><i></i><i></i></span> 正在查看报告…</div>');
      thread.scrollIntoView({ block: 'end', behavior: 'smooth' });
    }
    if (input) {
      input.value = '';
      input.disabled = true;
    }
    if (sendBtn) sendBtn.disabled = true;
    try {
      const res = await api(`/reports/${state.currentReport.id}/ask`, { method: 'POST', json: { question: q } });
      state.qaMessages.push({ role: 'user', text: q });
      state.qaMessages.push({ role: 'assistant', text: res.answer, refused: res.refused, emergency: res.emergency });
      const pending = $('#qaPending');
      if (pending) pending.remove();
      const t = $('#qaThread');
      if (t) {
        t.insertAdjacentHTML('beforeend', qaBubbleTemplate({ role: 'assistant', text: res.answer, refused: res.refused, emergency: res.emergency }));
        t.lastElementChild.scrollIntoView({ block: 'end', behavior: 'smooth' });
      }
    } catch (err) {
      const pending = $('#qaPending');
      if (pending) pending.remove();
      toast(err.message);
    } finally {
      state.qaBusy = false;
      const inp = $('#qaInput');
      if (inp) {
        inp.disabled = false;
        inp.focus();
      }
      const sb = $('.send-btn');
      if (sb) sb.disabled = false;
    }
  }

  init();
})();
