const api = require('../../utils/api');

Page({
  data: {
    loading: true,
    reminders: [],
    pendingCount: 0,
  },

  onShow() {
    this.load();
  },

  async load() {
    try {
      const res = await api.request('/reminders');
      const reminders = (res.reminders || []).map((item) => {
        const statusClass = item.status === 'done' ? 'done' : item.overdue ? 'overdue' : 'pending';
        let statusText = '已完成';
        if (item.status === 'pending') {
          if (item.overdue) statusText = '已到期';
          else if (item.days_until === 0) statusText = '今天';
          else statusText = `还有 ${item.days_until} 天`;
        }
        return Object.assign({}, item, {
          statusClass,
          statusText,
          metaText: `${item.department || '全科'} · ${item.due_date}`,
        });
      });
      this.setData({
        loading: false,
        reminders,
        pendingCount: reminders.filter((item) => item.status === 'pending').length,
      });
    } catch (err) {
      this.setData({ loading: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  async markDone(e) {
    const id = e.currentTarget.dataset.id;
    try {
      await api.request(`/reminders/${id}/done`, { method: 'POST' });
      await this.load();
      wx.showToast({ title: '已标记完成', icon: 'success' });
    } catch (err) {
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  openReport(e) {
    const reportId = e.currentTarget.dataset.report;
    wx.navigateTo({ url: `/pages/result/result?id=${reportId}` });
  },

  goHome() {
    wx.reLaunch({ url: '/pages/index/index' });
  },
});
