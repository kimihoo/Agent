function baseUrl() {
  const app = getApp();
  return (app && app.globalData && app.globalData.apiBase) || 'http://127.0.0.1:8000/api';
}

function request(path, options = {}) {
  return new Promise((resolve, reject) => {
    const sessionId = wx.getStorageSync('dj_session_id');
    const header = Object.assign({ 'Content-Type': 'application/json' }, options.header || {});
    if (sessionId) header['X-Session-Id'] = sessionId;
    wx.request({
      url: baseUrl() + path,
      method: options.method || 'GET',
      data: options.data,
      header,
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
          return;
        }
        const detail = res.data && res.data.detail;
        const message = Array.isArray(detail)
          ? detail.map((item) => item.msg || '').filter(Boolean).join('；')
          : (detail || `请求失败（${res.statusCode}）`);
        const err = new Error(message);
        err.statusCode = res.statusCode;
        reject(err);
      },
      fail() {
        reject(new Error('无法连接后端，请确认服务已启动并在开发者工具中关闭域名校验'));
      },
    });
  });
}

function upload(filePath, fileName) {
  return new Promise((resolve, reject) => {
    const sessionId = wx.getStorageSync('dj_session_id');
    const header = sessionId ? { 'X-Session-Id': sessionId } : {};
    wx.uploadFile({
      url: baseUrl() + '/reports/upload',
      filePath,
      name: 'file',
      header,
      success(res) {
        let data = null;
        try {
          data = JSON.parse(res.data || '{}');
        } catch (e) {
          data = null;
        }
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(data);
          return;
        }
        const detail = data && data.detail;
        reject(new Error(typeof detail === 'string' ? detail : `上传失败（${res.statusCode}）`));
      },
      fail() {
        reject(new Error('上传失败，请检查网络或文件大小'));
      },
    });
  });
}

module.exports = { request, upload };
