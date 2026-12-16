# 懂检 · AI 体检报告解读与健康管理 MVP

面向中国大陆、微信小程序场景的 **体检报告解读 + 90 天健康管理 + 复查提醒** 可运行 MVP 骨架。

核心原则：

- **不做诊断、不开处方**：输出风险分层、就医建议、生活方式行动清单与就诊摘要。
- **规则引擎兜底安全**：风险等级、红线指标、急症提示、复查时间全部由确定性代码判定，LLM 只负责可选的总结润色。
- **默认离线可运行**：不配置任何外部模型也可完整体验；示例数据与解析器均内置。
- **隐私与知情同意前置**：单独同意敏感健康信息、支持删除单份报告与删除全部数据。

---

## 1. 快速启动

```bash
# 1. 安装依赖（仓库已带 .venv 时可跳过创建）
cd /workspace
uv venv .venv --python python3
uv pip install --python .venv/bin/python -r backend/requirements.txt

# 2. 启动服务（默认 http://127.0.0.1:8000）
cd /workspace/backend
../.venv/bin/python run.py
```

打开 <http://127.0.0.1:8000> 即可使用移动端 Web MVP（完整功能，已在浏览器自动化中跑通）。
接口文档：<http://127.0.0.1:8000/docs>；健康检查：`GET /api/health`。

### 运行测试

```bash
cd /workspace/backend
../.venv/bin/python -m pytest -q
```

测试覆盖：知情同意与访问控制、完整解读闭环、跨报告趋势、急症示例与症状红线、TXT / JSON 上传解析、用户校对修改、问答拒答与急症分流、规则引擎边界、级联删除。

---

## 2. 已实现的功能

- **知情同意**：服务定位说明、用户协议/隐私政策要点弹层、敏感个人信息单独同意（双勾选）。
- **健康档案**：性别、年龄、身高体重、孕期、慢病、用药、当前症状、运动频率、健康目标、BMI 计算。
- **报告上传**：
  - 点击 4 个内置示例报告直接体验（血脂/代谢、复查对比、高血糖警示、女性甲功/贫血）。
  - `TXT` 轻量解析（按指标别名逐行识别，如 `LDL-C 3.8 mmol/L 0-3.4`）。
  - `JSON` 结构化导入（支持未知指标与自定义参考区间）。
  - 图片/PDF 在演示模式下明确回退为示例报告（`extraction_mode=demo_fallback`），不会假装完成了 OCR。
- **用户校对**：逐项核对/修改数值与文本，确认后才会生成解读。
- **规则引擎**：25+ 内置指标，覆盖血压、血糖、血脂、肝功、尿酸、肾功能、血常规、甲功、电解质、尿常规、超声提示；含 BMI 派生、风险分层、红线/急症判定、复查计划聚合。
- **解读与计划**：整体结论、异常项解释与建议、科室/复查、90 天行动重点、饮食/运动/监测清单、复查时间表。
- **就诊摘要**：结构化文本，一键复制给医生看。
- **趋势对比**：第二份报告自动对比上一份，异常项显示变化；提供跨报告趋势序列与折线图（Web）。
- **复查提醒**：解读后自动生成，支持列表与“标记已完成”。
- **受限问答**：仅基于当前报告回答；用药/剂量/停药/诊断问题安全拒答；急症关键词立即引导就医/120。
- **数据删除**：删除单份报告（级联提醒）、删除会话全部数据。

---

## 3. 项目结构

```text
/workspace
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口、CORS、静态站点挂载
│   │   ├── api.py               # REST 接口
│   │   ├── db.py                # SQLite 表结构与连接
│   │   ├── config.py            # 环境变量与路径
│   │   ├── schemas.py           # Pydantic 请求模型
│   │   ├── data/
│   │   │   ├── indicators.py    # 指标字典 / 参考区间 / 别名
│   │   │   └── demo_reports.py  # 4 个示例报告（日期相对今天动态生成）
│   │   └── services/
│   │       ├── extractor.py     # 抽取适配层：示例/TXT/JSON/演示回退
│   │       ├── rules.py         # 规则引擎：风险分层、红线、复查聚合
│   │       ├── interpreter.py   # 总结、90 天计划、就诊摘要、趋势挂接
│   │       ├── qa.py            # 受限问答与安全拒答
│   │       ├── safety.py        # 免责声明、禁用语检查
│   │       └── llm.py           # 可选 OpenAI 兼容润色适配
│   ├── tests/                   # pytest 自动化测试
│   ├── requirements.txt
│   └── run.py
├── web/                         # 移动端 Web MVP（由后端 / 直接托管）
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── miniprogram/                 # 微信原生小程序骨架（同一套 API）
│   ├── app.js / app.json / app.wxss
│   ├── utils/api.js
│   └── pages/{index,profile,review,result,reminders}/
└── README.md
```

---

## 4. 接口一览（前缀 `/api`）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 服务状态、demo / LLM 模式 |
| GET | `/meta` | 同意版本、急症症状清单、免责声明、上传限制 |
| POST | `/sessions` | 创建匿名会话 |
| GET | `/sessions/{id}` | 会话与同意状态 |
| POST | `/sessions/{id}/consent` | 记录知情同意（需 `agreed` 与 `sensitive_consent` 同时为真） |
| DELETE | `/sessions/{id}` | 删除会话及全部数据 |
| GET/PUT | `/profile` | 读取 / 保存健康档案（需 `X-Session-Id`） |
| GET | `/demo/samples` | 示例报告列表（含示例档案） |
| POST | `/reports/demo` | 用示例报告创建待核对报告 |
| POST | `/reports/upload` | 上传文件（multipart `file`），支持 TXT / JSON / 图片演示回退 |
| GET | `/reports` | 报告列表（摘要） |
| GET | `/reports/{id}` | 报告详情（指标 + 解读） |
| PATCH | `/reports/{id}/review` | 校对指标、确认所有项（修改后会使旧解读失效） |
| POST | `/reports/{id}/analyze` | 生成解读、计划、就诊摘要与复查提醒 |
| GET | `/reports/{id}/trends` | 跨报告数值趋势序列 |
| POST | `/reports/{id}/ask` | 受限问答（需先生成解读） |
| DELETE | `/reports/{id}` | 删除单份报告及其提醒 |
| GET | `/reminders` | 复查提醒列表 |
| POST | `/reminders/{id}/done` | 标记提醒已完成 |

除会话创建、同意与 `/meta`、`/demo/samples` 外，其余接口均需请求头 `X-Session-Id`，且已完成知情同意。

---

## 5. 接入真实 OCR / LLM 的扩展点

### OCR 与结构化抽取

入口在 `backend/app/services/extractor.py`：

- 当前：
  - 示例报告：`build_demo_report`
  - TXT：`_parse_text_report`
  - JSON：`_parse_json_report`
  - 图片/PDF：`extract_upload` 中演示回退，返回 `extraction_mode=demo_fallback` 与明确提示。
- 接入生产 OCR 时，实现“文件 → `indicators` JSON”的适配，并保持 `normalize_indicator` 的输出结构不变即可，前端与规则引擎无需改动：
  - 推荐 OCR：PaddleOCR / PP-Structure 自托管，或带数据处理协议的境内云 OCR。
  - 推荐抽取：国产已备案大模型的结构化输出（JSON Schema），对低置信度字段要求用户校对。
  - 关注单位换算、参考区间缺失标记 `unknown`、红线指标二次校验。

### 可选 LLM 总结润色

默认不启用（`generation_mode=rules_template`）。配置后仅用于润色“总结”文案，风险分级与建议不交给模型：

```bash
export LLM_API_KEY="sk-..."
export LLM_BASE_URL="https://api.deepseek.com/v1"   # OpenAI 兼容地址
export LLM_MODEL="deepseek-chat"
cd /workspace/backend && ../.venv/bin/python run.py
```

- 只发送结构化结果摘要，不发送姓名/手机号等身份信息。
- 输出经过禁用词安全检查和长度校验，失败时回退模板。
- 调用失败不会影响主流程。

### 其他环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `DEMO_MODE` | `true` | 图片/PDF 是否允许演示回退；设为 `false` 后未接 OCR 会直接报错 |
| `DATABASE_PATH` | `backend/data/health_mvp.db` | SQLite 文件路径 |
| `APP_DATA_DIR` | `backend/data` | 数据目录 |

---

## 6. 微信小程序骨架

`miniprogram/` 使用原生小程序框架与同一套后端 API，包含页面：

- `pages/index`：知情同意、首页、示例报告、拍照/相册上传、报告列表
- `pages/profile`：健康档案与删除全部数据
- `pages/review`：指标核对与确认
- `pages/result`：风险结论、异常解读、趋势文本、90 天计划、复查时间表、就诊摘要、受限问答
- `pages/reminders`：复查提醒与标记完成

使用方式：

1. 先启动后端（`http://127.0.0.1:8000`）。
2. 用微信开发者工具导入 `miniprogram/` 目录，测试号 AppID 即可。
3. `project.config.json` 已设置 `urlCheck: false`；如仍被拦截，在开发者工具「详情 → 本地设置」勾选“不校验合法域名”。
4. 后端地址在 `miniprogram/app.js` 的 `globalData.apiBase` 修改；真机/上线需替换为已备案的 HTTPS 域名。
5. 小程序端的图片上传在演示模式下同样回退示例报告；TXT/JSON/PDF 解析与趋势折线图请使用 Web 预览。

> 说明：Web 预览已通过浏览器自动化验证完整闭环；小程序骨架通过了 JS/JSON/WXML 基础语法校验，但未在微信开发者工具中实机运行，需按上面步骤在工具中预览。

---

## 7. 生产化前必须替换 / 补齐的事项

1. **医疗内容审核**：内置阈值与科普文案仅为演示，上线前需由执业医师/健康管理师逐条审核并版本化；补充更多体检机构模板与指标。
2. **合规**：完成小程序备案、域名 ICP 备案、类目与 AIGC/生成式 AI 相关合规；非诊疗定位、固定免责声明、AI 生成标识、投诉入口；健康信息单独同意与最小化采集。
3. **身份与支付**：接入 `wx.login` 与用户体系；注册个体工商户/公司并开通微信支付；定价与退款规则。
4. **数据安全**：从 SQLite 迁移到 PostgreSQL（+ pgvector）、对象存储加密、访问控制与审计日志、留存期限、导出与删除 SLA；外部 OCR/LLM 走数据处理协议。
5. **安全评测**：积累 100+ 份脱敏/合成报告的字段级标注评测集，关键字段准确率、红线召回率与不安全输出回归测试纳入 CI。
6. **留存与触达**：微信订阅消息提醒、家庭成员档案、复查再上传引导、订阅会员。
7. **Web 预览定位**：`web/` 用于快速演示与评审；正式产品以小程序或同构前端为准，同时补齐无障碍与弱网体验。

---

## 8. 免责声明

本项目仅用于健康管理产品原型演示，**不构成医疗诊断、治疗方案或用药建议**，不能替代医生面诊。如出现胸痛、呼吸困难、意识模糊等急症，请立即拨打 120 或前往急诊。
