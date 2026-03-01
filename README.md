# newhand 项目

## 🎯 项目简介

一个包含爬虫系统和知识库的完整项目，主要功能包括：

- 🕷️ **网络爬虫**：支持自动登录、多线程爬取、Robots协议检查
- 📚 **知识库系统**：支持知识存储、搜索、分类管理
- 📊 **数据可视化**：包含销售数据分析和仪表板
- 🖥️ **Web界面**：基于Streamlit的交互式UI

## 📁 目录结构

```
newhand/
├── auto_login_crawler.py     # 爬虫核心
├── crawler_ui.py            # Web界面
├── config.ini               # 配置文件
├── requirements_ui.txt      # 依赖清单
├── trae_first/              # 知识库系统
│   ├── knowledge_storage.py  # 存储模块
│   └── knowledge_base.py     # 调用模块
├── UI使用说明.md            # 使用说明
└── README.md               # 项目说明
```

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements_ui.txt
```

### 2. 运行爬虫UI
```bash
streamlit run crawler_ui.py
```

### 3. 运行知识库
```bash
python -m trae_first.knowledge_base
```

## 📦 主要功能

### 爬虫系统
- ✅ 自动登录网站
- ✅ 多线程并发爬取
- ✅ Robots协议检查
- ✅ 自适应延迟
- ✅ 数据导出（JSON/CSV）

### 知识库系统
- ✅ 知识条目管理
- ✅ 分类管理
- ✅ 搜索功能
- ✅ 模糊匹配
- ✅ 相关推荐

## 📄 许可证

MIT License
