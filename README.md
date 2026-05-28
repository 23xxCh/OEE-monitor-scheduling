# OEE 监控与智能排产系统

工业级 OEE（设备综合效率）监控平台 + OR-Tools 智能排产，对标舍弗勒精益生产需求。

## 🎯 核心功能

| 模块 | 功能 | 技术 |
|------|------|------|
| **OEE 计算** | 可用率×性能率×合格率，六大损失分析 | Python |
| **智能排产** | OR-Tools 约束求解 vs 规则排产对比 | OR-Tools CP-SAT |
| **实时看板** | 深色工业风格，设备排名/趋势/甘特图 | Streamlit + Plotly |
| **数据模拟** | 3条产线、5台设备、30天生产数据 | Pandas |

## 📊 OEE 指标体系

```
OEE = 可用率(A) × 性能率(P) × 合格率(Q)

可用率损失: 设备故障、换型调整
性能率损失: 短暂停机、速度降低
合格率损失: 过程缺陷、启动损失
```

## 🚀 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 生成模拟数据
python data/generate_data.py

# 启动看板
streamlit run app/dashboard.py
```

## 📂 项目结构

```
OEE-monitor-scheduling/
├── data/
│   ├── generate_data.py       # 生产数据模拟器
│   └── production_data.csv    # 生成的数据
├── models/
│   ├── oee_engine.py          # OEE 计算引擎
│   └── scheduler.py           # 智能排产模块
├── app/
│   └── dashboard.py           # Streamlit 看板
├── docs/
├── requirements.txt
└── README.md
```

## 🏗️ 排产算法对比

| 算法 | 策略 | 适用场景 |
|------|------|---------|
| 规则排产 | 按优先级排序，贪心分配 | 简单场景，快速响应 |
| OR-Tools | CP-SAT 约束求解，最小化 makespan | 复杂场景，全局最优 |

## 📈 看板页面

1. **OEE 总览** — 设备排名、仪表盘、整体 OEE
2. **六大损失分析** — 可用率/性能率/合格率损失明细
3. **智能排产** — 工单列表 + 甘特图 + 对比分析
4. **趋势分析** — OEE 日趋势、班次对比、产品对比
