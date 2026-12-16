const api = require('../../utils/api');

const FLAG_LABEL = {
  high: '偏高',
  low: '偏低',
  positive: '阳性',
  note: '提示',
  normal: '正常',
  unknown: '待核对',
};

Page({
  data: {
    loading: true,
    busy: false,
    busyText: '',
    examType: '',
    reportDate: '',
    extractionNote: '',
    demoNote: false,
    demoWarn: false,
    indicators: [],
  },

  onLoad(options) {
    this.reportId = options.id;
    this.load();
  },

  async load() {
    try {
      const res = await api.request(`/reports/${this.reportId}`);
      const report = res.report;
      if (report.status === 'analyzed') {
        wx.redirectTo({ url: `/pages/result/result?id=${this.reportId}` });
        return;
      }
      const indicators = report.indicators.map((ind) => this.decorateIndicator(ind));
      this.setData({
        loading: false,
        examType: report.exam_type,
        reportDate: report.report_date,
        extractionNote: report.extraction_note || '',
        demoNote: report.extraction_mode !== 'demo_sample',
        demoWarn: report.extraction_mode === 'demo_fallback',
        indicators,
      });
    } catch (err) {
      this.setData({ loading: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  decorateIndicator(ind) {
    const flag = ind.abnormal || 'unknown';
    const isNumeric = ind.value !== null && ind.value !== undefined;
    let rowClass = '';
    if (isNumeric) {
      if (flag === 'high' || flag === 'positive') rowClass = 'row-warn';
      else if (flag === 'low') rowClass = 'row-blue';
      else if (flag === 'note') rowClass = 'row-note';
    } else {
      rowClass = 'row-note';
    }
    return {
      id: ind.id,
      name: ind.name,
      rawName: ind.raw_name && ind.raw_name !== ind.name ? ind.raw_name : '',
      isNumeric,
      inputValue: isNumeric ? String(ind.value) : (ind.value_text || ''),
      unit: ind.unit || '',
      refText: ind.ref_text || '',
      flagLabel: FLAG_LABEL[flag] || flag,
      flagClass: `flag-${flag}`,
      rowClass,
      lowConf: ind.confidence !== undefined && ind.confidence !== null && ind.confidence < 0.92,
    };
  },

  onIndicatorInput(e) {
    const index = e.currentTarget.dataset.index;
    this.setData({ [`indicators[${index}].inputValue`]: e.detail.value });
  },

  confirmAnalyze() {
    if (this.data.busy) return;
    const items = [];
    for (let i = 0; i < this.data.indicators.length; i += 1) {
      const ind = this.data.indicators[i];
      const raw = String(ind.inputValue || '').trim();
      if (ind.isNumeric) {
        const num = Number(raw);
        if (raw === '' || Number.isNaN(num)) {
          wx.showToast({ title: `请填写有效数值：${ind.name}`, icon: 'none' });
          return;
        }
        items.push({ id: ind.id, value: num, confirmed: true });
      } else {
        if (!raw) {
          wx.showToast({ title: `请填写结果：${ind.name}`, icon: 'none' });
          return;
        }
        items.push({ id: ind.id, value_text: raw, confirmed: true });
      }
    }
    if (!items.length) return;
    this.setData({ busy: true, busyText: '正在生成解读与行动计划…' });
    api.request(`/reports/${this.reportId}/review`, { method: 'PATCH', data: { items } })
      .then(() => api.request(`/reports/${this.reportId}/analyze`, { method: 'POST' }))
      .then(() => {
        this.setData({ busy: false });
        wx.redirectTo({ url: `/pages/result/result?id=${this.reportId}` });
      })
      .catch((err) => {
        this.setData({ busy: false });
        wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
      });
  },
});
