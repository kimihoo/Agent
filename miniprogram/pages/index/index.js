const api = require('../../utils/api');

const SEX_LABEL = { male: '男', female: '女', other: '其他' };

function bmiInfo(profile) {
  if (!profile) return { text: '', cls: '' };
  const h = Number(profile.height_cm);
  const w = Number(profile.weight_kg);
  if (!h || !w) return { text: '', cls: '' };
  const bmi = Math.round((w / ((h / 100) ** 2)) * 10) / 10;
  let label = '正常';
  let cls = 'risk-low';
  if (bmi < 18.5) {
    label = '偏低';
    cls = 'risk-medium';
  } else if (bmi >= 28) {
    label = '肥胖';
    cls = 'risk-high';
  } else if (bmi >= 24) {
    label = '超重';
    cls = 'risk-medium';
  }
  return { text: `${bmi} · ${label}`, cls };
}

Page({
  data: {
    ready: false,
    busy: false,
    busyText: '',
    consented: false,
    agreeService: false,
    agreeSensitive: false,
    canConsent: false,
    meta: null,
    samples: [],
    profile: null,
    profileLine: '',
    profileSub: '',
    bmiText: '',
    reports: [],
    pendingCount: 0,
    overdueCount: 0,
  },

  onLoad() {
    this.init();
  },

  onShow() {
    if (this._inited && this.data.consented) {
      this.refreshData();
    }
  },

  async init() {
    try {
      const [meta, samplesRes] = await Promise.all([
        api.request('/meta'),
        api.request('/demo/samples'),
      ]);
      const samples = (samplesRes.samples || []).map((sample, index) => Object.assign({}, sample, {
        indexLabel: String(index + 1).padStart(2, '0'),
      }));
      this.setData({ meta, samples });

      const sessionId = wx.getStorageSync('dj_session_id');
      if (sessionId) {
        try {
          const session = await api.request(`/sessions/${sessionId}`);
          if (session.consented) {
            this._inited = true;
            await this.loadAll();
            this.setData({ consented: true, ready: true });
            return;
          }
          this.setData({ consented: false, ready: true });
          return;
        } catch (err) {
          if (String(err.message).includes('不存在')) {
            wx.removeStorageSync('dj_session_id');
          }
        }
      }
      this.setData({ consented: false, ready: true });
    } catch (err) {
      wx.showModal({ title: '无法连接服务', content: err.message, showCancel: false });
      this.setData({ ready: true });
    }
  },

  async loadAll() {
    const [profileRes, reportsRes, remindersRes] = await Promise.all([
      api.request('/profile'),
      api.request('/reports'),
      api.request('/reminders'),
    ]);
    const profile = profileRes.profile;
    const reports = (reportsRes.reports || []).map((item) => this.decorateReport(item));
    const reminders = remindersRes.reminders || [];
    const pending = reminders.filter((item) => item.status === 'pending');

    let profileLine = '';
    let profileSub = '';
    let bmiText = '';
    if (profile) {
      profileLine = `${SEX_LABEL[profile.sex] || '其他'} · ${profile.age} 岁 · ${profile.height_cm}cm / ${profile.weight_kg}kg`;
      profileSub = profile.goal ? `目标：${profile.goal}` : '尚未填写健康目标';
      bmiText = bmiInfo(profile).text;
    }

    this.setData({
      profile,
      profileLine,
      profileSub,
      bmiText,
      reports,
      pendingCount: pending.length,
      overdueCount: pending.filter((item) => item.overdue).length,
    });
  },

  async refreshData() {
    try {
      await this.loadAll();
    } catch (err) {
      // 静默刷新失败时不打断页面
    }
  },

  decorateReport(report) {
    const analyzed = report.status === 'analyzed';
    return Object.assign({}, report, {
      badgeText: analyzed && report.risk_label ? report.risk_label : '待核对',
      badgeClass: analyzed && report.risk_level ? `risk-${report.risk_level}` : 'badge-draft',
      countText: report.counts ? `需关注 ${report.counts.total} 项` : `共 ${report.indicator_count} 项指标 · 待确认`,
    });
  },

  onConsentChange(e) {
    const values = e.detail.value || [];
    const agreeService = values.includes('service');
    const agreeSensitive = values.includes('sensitive');
    this.setData({ agreeService, agreeSensitive, canConsent: agreeService && agreeSensitive });
  },

  async acceptConsent() {
    if (!this.data.canConsent) return;
    this.setData({ busy: true, busyText: '正在进入…' });
    try {
      let sessionId = wx.getStorageSync('dj_session_id');
      if (!sessionId) {
        const created = await api.request('/sessions', { method: 'POST' });
        sessionId = created.session_id;
        wx.setStorageSync('dj_session_id', sessionId);
      }
      const version = (this.data.meta && this.data.meta.consent_version) || '';
      await api.request(`/sessions/${sessionId}/consent`, {
        method: 'POST',
        data: { agreed: true, sensitive_consent: true, version },
      });
      this._inited = true;
      await this.loadAll();
      this.setData({ consented: true, busy: false });
    } catch (err) {
      this.setData({ busy: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  goProfile() {
    wx.navigateTo({ url: '/pages/profile/profile' });
  },

  goReminders() {
    wx.navigateTo({ url: '/pages/reminders/reminders' });
  },

  ensureProfile() {
    if (this.data.profile) return true;
    wx.showToast({ title: '请先完善健康档案', icon: 'none' });
    setTimeout(() => this.goProfile(), 400);
    return false;
  },

  chooseReport() {
    if (!this.ensureProfile()) return;
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        const file = res.tempFiles && res.tempFiles[0];
        if (file) this.uploadReport(file.tempFilePath);
      },
    });
  },

  async uploadReport(filePath) {
    this.setData({ busy: true, busyText: '正在读取报告…' });
    try {
      const res = await api.upload(filePath);
      this.setData({ busy: false });
      wx.navigateTo({ url: `/pages/review/review?id=${res.report.id}` });
    } catch (err) {
      this.setData({ busy: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  async useSample(e) {
    const id = e.currentTarget.dataset.id;
    const sample = this.data.samples.find((item) => item.id === id);
    if (!sample) return;
    this.setData({ busy: true, busyText: '正在加载示例报告…' });
    try {
      if (!this.data.profile) {
        await api.request('/profile', { method: 'PUT', data: sample.profile });
      }
      const res = await api.request('/reports/demo', {
        method: 'POST',
        data: { sample_id: id },
      });
      this.setData({ busy: false });
      wx.navigateTo({ url: `/pages/review/review?id=${res.report.id}` });
    } catch (err) {
      this.setData({ busy: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  async openReport(e) {
    const id = e.currentTarget.dataset.id;
    this.setData({ busy: true, busyText: '加载报告中…' });
    try {
      const res = await api.request(`/reports/${id}`);
      this.setData({ busy: false });
      const page = res.report.status === 'analyzed' ? 'result' : 'review';
      wx.navigateTo({ url: `/pages/${page}/${page}?id=${id}` });
    } catch (err) {
      this.setData({ busy: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },
});
