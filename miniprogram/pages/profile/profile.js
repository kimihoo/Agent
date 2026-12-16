const api = require('../../utils/api');

const SEX_OPTIONS = [
  { value: 'male', label: '男' },
  { value: 'female', label: '女' },
  { value: 'other', label: '其他' },
];
const CHRONIC_PRESET = ['高血压', '糖尿病', '高血脂', '脂肪肝', '痛风/高尿酸', '贫血', '甲状腺疾病'];
const EXERCISE_PRESET = ['很少运动', '每周 1–2 次', '每周 2–3 次', '每周 4 次以上'];

function computeBmi(height, weight) {
  const h = Number(height);
  const w = Number(weight);
  if (!h || !w || h < 80 || h > 250 || w < 20 || w > 300) {
    return 'BMI：填写身高体重后自动计算';
  }
  const bmi = Math.round((w / ((h / 100) ** 2)) * 10) / 10;
  let label = '正常';
  if (bmi < 18.5) label = '偏低';
  else if (bmi >= 28) label = '肥胖';
  else if (bmi >= 24) label = '超重';
  return `BMI ${bmi} · ${label}`;
}

function syncChecked(options, values) {
  const set = new Set(values || []);
  return options.map((item) => Object.assign({}, item, { checked: set.has(item.name) }));
}

Page({
  data: {
    sexLabels: SEX_OPTIONS.map((item) => item.label),
    sexIndex: 0,
    age: '',
    height: '',
    weight: '',
    bmiText: 'BMI：填写身高体重后自动计算',
    isPregnant: false,
    showPregnancy: false,
    chronicOptions: CHRONIC_PRESET.map((name) => ({ name, checked: false })),
    symptomsOptions: [],
    exerciseOptions: EXERCISE_PRESET,
    exerciseIndex: 0,
    meds: '',
    goal: '',
    saving: false,
  },

  async onLoad() {
    try {
      const [profileRes, meta] = await Promise.all([api.request('/profile'), api.request('/meta')]);
      const p = profileRes.profile || {};
      const chronicConditions = p.chronic_conditions || [];
      const symptoms = p.symptoms || [];
      const chronicNames = Array.from(new Set(CHRONIC_PRESET.concat(chronicConditions)));
      const exerciseList = Array.from(new Set(EXERCISE_PRESET.concat(p.exercise ? [p.exercise] : [])));
      const sexIndex = Math.max(0, SEX_OPTIONS.findIndex((item) => item.value === p.sex));
      const exerciseIndex = Math.max(0, exerciseList.indexOf(p.exercise || ''));
      this.setData({
        sexIndex,
        age: p.age !== undefined && p.age !== null ? String(p.age) : '',
        height: p.height_cm !== undefined && p.height_cm !== null ? String(p.height_cm) : '',
        weight: p.weight_kg !== undefined && p.weight_kg !== null ? String(p.weight_kg) : '',
        isPregnant: !!p.is_pregnant,
        showPregnancy: p.sex === 'female',
        chronicOptions: chronicNames.map((name) => ({ name, checked: chronicConditions.includes(name) })),
        symptomsOptions: (meta.emergency_symptoms || []).map((name) => ({ name, checked: symptoms.includes(name) })),
        exerciseOptions: exerciseList,
        exerciseIndex,
        meds: (p.medications || []).join('、'),
        goal: p.goal || '',
      }, () => this.updateBmi());
    } catch (err) {
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  updateBmi() {
    this.setData({ bmiText: computeBmi(this.data.height, this.data.weight) });
  },

  onSexChange(e) {
    const sexIndex = Number(e.detail.value);
    const isFemale = SEX_OPTIONS[sexIndex].value === 'female';
    this.setData({ sexIndex, showPregnancy: isFemale, isPregnant: isFemale ? this.data.isPregnant : false });
  },

  onAgeInput(e) {
    this.setData({ age: e.detail.value });
  },

  onHeightInput(e) {
    this.setData({ height: e.detail.value });
    this.updateBmi();
  },

  onWeightInput(e) {
    this.setData({ weight: e.detail.value });
    this.updateBmi();
  },

  onPregnantChange(e) {
    this.setData({ isPregnant: !!e.detail.value });
  },

  onChronicChange(e) {
    const values = e.detail.value || [];
    this.setData({ chronicOptions: syncChecked(this.data.chronicOptions, values) });
  },

  onSymptomsChange(e) {
    const values = e.detail.value || [];
    this.setData({ symptomsOptions: syncChecked(this.data.symptomsOptions, values) });
  },

  onExerciseChange(e) {
    this.setData({ exerciseIndex: Number(e.detail.value) });
  },

  onMedsInput(e) {
    this.setData({ meds: e.detail.value });
  },

  onGoalInput(e) {
    this.setData({ goal: e.detail.value });
  },

  async saveProfile() {
    if (this.data.saving) return;
    const age = parseInt(this.data.age, 10);
    const height = parseFloat(this.data.height);
    const weight = parseFloat(this.data.weight);
    if (!age || age < 12 || age > 110) {
      wx.showToast({ title: '请填写 12–110 之间的年龄', icon: 'none' });
      return;
    }
    if (!height || height < 80 || height > 250) {
      wx.showToast({ title: '请填写有效的身高（cm）', icon: 'none' });
      return;
    }
    if (!weight || weight < 20 || weight > 300) {
      wx.showToast({ title: '请填写有效的体重（kg）', icon: 'none' });
      return;
    }
    const sex = SEX_OPTIONS[this.data.sexIndex].value;
    const payload = {
      sex,
      age,
      height_cm: height,
      weight_kg: weight,
      is_pregnant: sex === 'female' && !!this.data.isPregnant,
      chronic_conditions: this.data.chronicOptions.filter((item) => item.checked).map((item) => item.name),
      medications: (this.data.meds || '').split(/[,，、;；\n]/).map((s) => s.trim()).filter(Boolean),
      symptoms: this.data.symptomsOptions.filter((item) => item.checked).map((item) => item.name),
      exercise: this.data.exerciseOptions[this.data.exerciseIndex] || '',
      goal: (this.data.goal || '').trim(),
    };
    this.setData({ saving: true });
    try {
      await api.request('/profile', { method: 'PUT', data: payload });
      this.setData({ saving: false });
      wx.showToast({ title: '已保存', icon: 'success' });
      setTimeout(() => {
        wx.navigateBack({
          fail: () => wx.reLaunch({ url: '/pages/index/index' }),
        });
      }, 450);
    } catch (err) {
      this.setData({ saving: false });
      wx.showToast({ title: err.message, icon: 'none', duration: 2600 });
    }
  },

  deleteAll() {
    wx.showModal({
      title: '删除我的全部数据？',
      content: '当前会话的健康档案、全部报告、解读、问答记录与复查提醒都会被永久删除，且无法恢复。',
      confirmText: '全部删除',
      confirmColor: '#b42318',
      success: async (res) => {
        if (!res.confirm) return;
        const sessionId = wx.getStorageSync('dj_session_id');
        try {
          if (sessionId) await api.request(`/sessions/${sessionId}`, { method: 'DELETE' });
        } catch (err) {
          // 服务端会话不存在时也继续清理本地
        }
        wx.removeStorageSync('dj_session_id');
        wx.reLaunch({ url: '/pages/index/index' });
      },
    });
  },
});
