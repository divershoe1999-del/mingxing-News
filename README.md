# 📰 金融行业新闻早读

面向**金融初学者**的轻量级每日财经早读工具，自动抓取并整理**中国国内与国际**市场上与大宗商品及宏观经济相关的最新资讯，附带通俗易懂的板块导读、核心观察指标与金融术语解释。

## ✨ 覆盖板块

### 行业板块（能源 · 金属 · 新材料 · 农资）
- 🪨 **煤炭 (Coal)**：动力煤、焦煤、焦炭价格与供需（火电与煤化工成本锚）
- ⚡ **电力 (Power)**：全社会用电量、电价机制、火电/水电/绿电与电网投资
- 🔩 **铝 (Aluminum)**：电解铝（“固态电力”）、氧化铝、LME/沪铝价格与库存
- 💎 **硅 (Silicon)**：工业硅、多晶硅（光伏核心原料）与半导体硅材动态
- 🌾 **化肥 (Fertilizer)**：尿素、钾肥、磷肥价格、能源成本传导与农业需求
- 🏢 **REITs (不动产信托)**：公募 REITs 发行与扩募、分派率、中证 REITs 指数与海外 REITs 动态

### 宏观数据
- 🇨🇳 **国内宏观数据**：GDP、PMI、CPI、PPI、LPR、降准/降息、社融等
- 🌍 **国际宏观数据**：美联储 FOMC 利率决议、美国 CPI、非农就业(NFP)、美元指数、美债收益率等

---

## 🚀 快速开始

### 1. 环境准备
需要 Python 3.10+，安装依赖：

```bash
pip install -r requirements.txt
```

### 2. 一键启动网页看板 / 生成今日早读

> ♻️ **每日覆盖机制**：每次运行都会先清空 `output/` 中的旧数据，仅保留最新一期看板与报告（不保留上一日数据）。

```bash
# 方式 A：启动本地网页看板服务（推荐，支持在网页内直接点击“立即抓取并覆盖更新”）
python3 main.py --serve --open

# 方式 B：单次抓取并覆盖生成静态看板文件（output/index.html、output/latest.md、output/latest.json）
python3 main.py

# 只看指定板块，或调整抓取天数
python3 main.py --topics coal aluminum macro_cn --days 5

# 查看当前已配置的板块和已注册的插件模块
python3 main.py --list-modules
```

生成的最新文件固定保存在 `output/` 目录下（每次运行自动覆盖前一天）：
- `output/index.html`（交互式网页看板，支持按板块/国内外/关键词筛选与热词速查）
- `output/latest.md`（纯文本版早读，适合导入 Notion / Obsidian / 微信收藏）
- `output/latest.json`（结构化 JSON 快照，供看板 API 或二次开发读取）

---

## 🧩 可扩展架构设计

项目采用 **配置驱动 + 插件注册表（`ModuleRegistry`）** 架构，后续扩展非常轻松：

```text
├── config/
│   ├── settings.yaml       # 全局开关（天数、代理、启用哪些模块）
│   ├── topics.yaml         # 板块关键词、初学者导读、关注指标
│   └── glossary.yaml       # 金融初学者术语词典
├── src/
│   ├── collectors/         # 【采集层】BaseCollector + COLLECTOR_REGISTRY
│   ├── processors/         # 【处理层】BaseProcessor + PROCESSOR_REGISTRY
│   └── exporters/          # 【导出层】BaseExporter  + EXPORTER_REGISTRY
├── templates/
│   └── report.html.j2      # HTML 早读页面模板
└── main.py
```

### 场景 1：新增一个行业板块（零代码）
例如想加入**“铜 (Copper)”**或**“航运 (Shipping)”**，只需在 `config/topics.yaml` 中按相同格式新增一条记录，填好国内外搜索关键词与新手导读即可。

### 场景 2：新增一个数据源（例如接入财联社、AkShare、NewsAPI）
1. 在 `src/collectors/` 下新建文件，继承 `BaseCollector`
2. 使用 `@COLLECTOR_REGISTRY.register("my_source")` 注册
3. 在 `src/collectors/__init__.py` 导入它，并在 `config/settings.yaml` 的 `collectors.enabled` 中启用

### 场景 3：新增 AI 总结或消息推送（例如接入大模型总结、钉钉/飞书/邮件推送）
- **AI 摘要**：在 `src/processors/` 继承 `BaseProcessor` 并注册到 `PROCESSOR_REGISTRY`
- **消息推送**：在 `src/exporters/` 继承 `BaseExporter` 并注册到 `EXPORTER_REGISTRY`

---

## 🧪 运行测试

```bash
python3 -m unittest discover -s tests -v
```

> 免责声明：本项目仅用于公开财经资讯聚合与金融知识入门学习，不构成任何投资建议。
