const api = require('../../utils/api');

const QUICK_QUESTIONS = ['哪些指标最要紧？', '什么时候复查？', '饮食上注意什么？', '需要吃药吗？'];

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

function fmtNum(value) {
  if (value === null || value === undefined || value === '') return '—';
  const n = Number(value);
  if (Number.isNaN(n)) return String(value);
  if (Number.isInteger(n)) return String(n);
  return String(Number(n.toFixed(2)));
}

function riskHeadline(analysis) {
  if (analysis.emergency) return '存在需要立即重视的提示，请优先就医';
  if (analysis.risk_level === 'high') return '有需要尽快就医评估的异常，请别忽视';
  if (analysis.risk_level === 'medium') return '有几项指标需要关注，按计划调整与复查';
  return '整体情况较稳，继续保持好习惯';
}

Page({
  data: {
    loading: true,
    asking: false,
    lowOpen: false,
    reportId: '',
    examType: '',
    reportDate: '',
    riskClass: 'risk-low',
    riskLabel: '',
    riskHeadline: '',
    emergency: false,
    emergencyMessage: '',
    indicatorCount: 0,
    counts: { total: 0, high: 0, medium: 0, low: 0 },
    previousDate: '',
    summary: '',
    generationText: '',
    aiLabel: '',
    sources: [],
    specialNotes: [],
    primaryFindings: [],
    lowFindings: [],
    findingCount: 0,
    trends: [],
    planFocus: [],
    planDiet: [],
    planExercise: [],
    planMonitoring: [],
    followups: [],
    doctorText: '',
    quickQuestions: QUICK_QUESTIONS,
    qaMessages: [],
    question: '',
    disclaimer: '',
  },

  onLoad(options) {
    this.reportId = options.id;
    this.qaSeq = 0;
    this.load();
  },

  async load() {
    try {
      const [reportRes, trendsRes] = await Promise.all([
        api.request(`/reports/${this.reportId}`),
        api.request(`/reports/${this.reportId}/trends`).catch(() => ({ series: [] })),
      ]);
      const report = reportRes.report;
      if (report.status !== 'analyzed' || !report.analysis) {
        wx.redirectTo({ url: `/pages/review/review?id=${this.reportId}` });
        return;
      }
      const a = report.analysis;
      const counts = a.counts || { total: 0, high: 0, medium: 0, low: 0 };
      const findings = (a.findings || []).map((item) => this.decorateFinding(item));
      const primaryFindings = findings.filter((item) => item.risk !== 'low');
      const lowFindings = findings.filter((item) => item.risk === 'low');

      const today = todayISO();
      const followups = ((a.plan && a.plan.followups) || []).map((item) => {
        const dueDate = addDays(report.report_date, item.days || 0);
        return Object.assign({}, item, { dueDate, overdue: dueDate < today });
      });

      const trends = ((trendsRes && trendsRes.series) || [])
        .filter((series) => series.points && series.points.length >= 2)
        .slice(0, 6)
        .map((series) => {
          const values = series.points.map((point) => Number(point.value));
          const delta = Math.round((values[values.length - 1] - values[0]) * 100) / 100;
          const word = delta > 0 ? '上升' : delta < 0 ? '下降' : '持平';
          return {
            code: series.code,
            name: series.name,
            unit: series.unit || '',
            latest: fmtNum(values[values.length - 1]),
            deltaText: `较 ${series.points[0].report_date} ${word} ${fmtNum(Math.abs(delta))} ${series.unit || ''}`,
            pointsText: series.points.map((point) => `${point.report_date} ${fmtNum(point.value)}`).join('  →  '),
          };
        });

      this.setData({
        loading: false,
        reportId: this.reportId,
        examType: report.exam_type,
        reportDate: report.report_date,
        riskClass: `risk-${a.risk_level || 'low'}`,
        riskLabel: a.risk_label || '',
        riskHeadline: riskHeadline(a),
        emergency: !!a.emergency,
        emergencyMessage: a.emergency_message || '',
        indicatorCount: report.indicator_count || (report.indicators || []).length,
        counts,
        previousDate: a.previous_report_date || '',
        summary: a.summary || '',
        generationText: a.generation_mode === 'rules_template' ? '规则引擎 + 模板' : (a.generation_mode || 'rules_template'),
        aiLabel: a.ai_label || '',
        sources: a.sources || [],
        specialNotes: a.special_notes || [],
        primaryFindings,
        lowFindings,
        findingCount: findings.length,
        trends,
        planFocus: (a.plan && a.plan.focus) || [],
        planDiet: (a.plan && a.plan.diet) || [],
        planExercise: (a.plan && a.plan.exercise) || [],
        planMonitoring: (a.plan && a.plan.monitoring) || [],
        followups,
        doctorText: (a.doctor_summary && a.doctor_summary.text) || '',
        disclaimer: a.disclaimer || '',
      });
    } catch (err) {
      this.setData({ loading: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  decorateFinding(item) {
    let trendText = '';
    if (item.trend) {
      const arrow = item.trend.direction === 'up' ? '↑' : item.trend.direction === 'down' ? '↓' : '→';
      trendText = `较 ${item.trend.previous_date} ${arrow}${fmtNum(Math.abs(item.trend.delta))}`;
    }
    return Object.assign({}, item, {
      key: item.code,
      riskClass: `risk-${item.risk}`,
      trendText,
    });
  },

  toggleLow() {
    this.setData({ lowOpen: !this.data.lowOpen });
  },

  onQuestionInput(e) {
    this.setData({ question: e.detail.value });
  },

  sendFromInput() {
    this.sendQuestion(this.data.question);
  },

  onQuickQuestion(e) {
    this.sendQuestion(e.currentTarget.dataset.question);
  },

  async sendQuestion(text) {
    const q = String(text || '').trim();
    if (!q || this.data.asking) return;
    this.qaSeq += 1;
    const messages = this.data.qaMessages.concat([{ key: `m${this.qaSeq}`, role: 'user', text: q }]);
    this.setData({ qaMessages: messages, question: '', asking: true });
    try {
      const res = await api.request(`/reports/${this.reportId}/ask`, {
        method: 'POST',
        data: { question: q },
      });
      this.qaSeq += 1;
      const reply = {
        key: `m${this.qaSeq}`,
        role: 'assistant',
        text: res.answer,
        tag: res.emergency ? '急症提示' : (res.refused ? '安全拒答 · 建议面诊' : ''),
        bubbleClass: res.emergency ? 'qa-emergency' : (res.refused ? 'qa-refused' : ''),
      };
      this.setData({ qaMessages: this.data.qaMessages.concat([reply]), asking: false });
    } catch (err) {
      this.setData({ asking: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  copyDoctor() {
    wx.setClipboardData({
      data: this.data.doctorText,
      success: () => {
        wx.showToast({ title: '已复制摘要', icon: 'success' });
      },
    });
  },

  goReminders() {
    wx.navigateTo({ url: '/pages/reminders/reminders' });
  },

  goHome() {
    wx.reLaunch({ url: '/pages/index/index' });
  },

  deleteReport() {
    wx.showModal({
      title: '删除这份报告？',
      content: '报告、解读、问答记录与关联复查提醒会一并删除，且无法恢复。',
      confirmText: '删除',
      confirmColor: '#b42318',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await api.request(`/reports/${this.reportId}`, { method: 'DELETE' });
          wx.reLaunch({ url: '/pages/index/index' });
        } catch (err) {
          wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
        }
      },
    });
  },
});
