"""
OEE 监控与智能排产系统 - 工业级 Streamlit 看板 v2
深色工业风格，实时数据 + 告警 + 六大损失 + 智能排产 + 工业数据集
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys
import time
import json

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "models"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "data"))

from models.oee_engine import OEECalculator
from models.scheduler import create_sample_orders, schedule_greedy, schedule_with_ortools
from models.realtime import get_realtime_data, EQUIPMENTS

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="OEE 监控与智能排产系统",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 工业深色主题 CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@400;700&display=swap');

    .stApp {
        background: linear-gradient(135deg, #0a0a1a 0%, #0f1923 50%, #0a0a1a 100%);
        font-family: 'Roboto Mono', monospace;
    }
    .main .block-container { padding-top: 0.8rem; max-width: 1600px; }

    /* 标题 */
    h1 { color: #00e5ff !important; font-size: 1.8rem !important; text-transform: uppercase; letter-spacing: 2px; }
    h2, h3 { color: #4fc3f7 !important; }

    /* 指标卡片 */
    .stMetric {
        background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
        padding: 18px; border-radius: 12px;
        border: 1px solid #1e3a5f;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }
    .stMetric label { color: #90caf9 !important; font-size: 0.85rem !important; text-transform: uppercase; letter-spacing: 1px; }
    .stMetric [data-testid="stMetricValue"] { color: #ffffff !important; font-size: 32px !important; font-weight: 700; }

    /* 侧边栏 */
    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1b2a 0%, #1b2838 100%);
        border-right: 2px solid #1e3a5f;
    }

    /* 告警卡片 */
    .alert-critical {
        background: linear-gradient(90deg, #1a0000 0%, #2d0000 100%);
        padding: 12px 16px; border-radius: 8px;
        border-left: 4px solid #ff1744; margin: 6px 0;
        animation: pulse 2s infinite;
    }
    .alert-warning {
        background: linear-gradient(90deg, #1a1a00 0%, #2d2d00 100%);
        padding: 12px 16px; border-radius: 8px;
        border-left: 4px solid #ffab00; margin: 6px 0;
    }
    .alert-ok {
        background: linear-gradient(90deg, #001a00 0%, #002d00 100%);
        padding: 12px 16px; border-radius: 8px;
        border-left: 4px solid #00e676; margin: 6px 0;
    }
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.8; }
        100% { opacity: 1; }
    }

    /* 状态标签 */
    .status-running { color: #00e676; font-weight: bold; }
    .status-idle { color: #ffab00; font-weight: bold; }
    .status-fault { color: #ff1744; font-weight: bold; animation: pulse 1s infinite; }
    .status-changeover { color: #448aff; font-weight: bold; }

    /* 表格 */
    .stDataFrame { border: 1px solid #1e3a5f; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 数据加载
# ============================================================
@st.cache_data
def load_oee_data():
    data_path = os.path.join(os.path.dirname(__file__), "data", "production_data.csv")
    if not os.path.exists(data_path):
        from data.generate_data import generate_data
        generate_data(output_dir=os.path.join(os.path.dirname(__file__), "data"))
    return OEECalculator(data_path)


calc = load_oee_data()

# ============================================================
# 侧边栏
# ============================================================
with st.sidebar:
    st.markdown("## 🏭 OEE 监控系统")
    st.markdown("### Schaeffler 智能制造")
    st.markdown("---")

    page = st.radio("导航", [
        "📊 实时监控",
        "📈 OEE 总览",
        "📉 六大损失分析",
        "📋 智能排产",
        "📈 趋势分析",
        "🔬 工业数据集",
    ])

    st.markdown("---")
    st.markdown("### ⚙️ 筛选")
    all_equips = list(set(r["equipment"] for r in calc.records))
    selected_equip = st.selectbox("设备", ["全部"] + all_equips)

    st.markdown("---")
    st.markdown("### 📊 系统状态")
    st.markdown(f"**设备数**: {len(EQUIPMENTS)}")
    st.markdown(f"**数据记录**: {len(calc.records):,}")
    st.markdown(f"**更新时间**: {time.strftime('%H:%M:%S')}")


# ============================================================
# 页面1: 实时监控
# ============================================================
if page == "📊 实时监控":
    st.title("📊 实时产线监控")

    # 获取实时数据
    realtime = get_realtime_data()

    # 告警统计
    alerts = [d for d in realtime if d["alert"]]
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        running = len([d for d in realtime if d["status"] == "running"])
        st.metric("🟢 运行中", f"{running}/{len(realtime)}")
    with col2:
        fault = len([d for d in realtime if d["status"] == "fault"])
        st.metric("🔴 故障", f"{fault}")
    with col3:
        avg_oee = np.mean([d["oee"] for d in realtime if d["status"] == "running"])
        st.metric("📊 平均 OEE", f"{avg_oee:.1%}")
    with col4:
        st.metric("⚠️ 告警", f"{len(alerts)}")

    st.markdown("---")

    # 设备状态卡片
    st.subheader("设备状态")
    cols = st.columns(len(realtime))
    for i, (col, data) in enumerate(zip(cols, realtime)):
        with col:
            status_emoji = {"running": "🟢", "idle": "🟡", "fault": "🔴", "changeover": "🔵"}
            emoji = status_emoji.get(data["status"], "⚪")

            oee_color = "#00e676" if data["oee"] >= 0.85 else "#ffab00" if data["oee"] >= 0.60 else "#ff1744"

            alert_html = ""
            if data["alert"]:
                alert_html = f'<div class="alert-critical">⚠️ {data["alert"]}</div>'

            st.markdown(f"""
            <div style="background:linear-gradient(145deg,#1a1a2e,#16213e);padding:16px;border-radius:12px;border:1px solid #1e3a5f;height:280px;">
                <div style="font-size:14px;color:#90caf9;text-transform:uppercase;">{emoji} {data['equipment']}</div>
                <div style="font-size:10px;color:#546e7a;">{data['line']}</div>
                <div style="font-size:42px;font-weight:700;color:{oee_color};margin:8px 0;">{data['oee']:.1%}</div>
                <div style="font-size:11px;color:#78909c;">
                    状态: <span class="status-{data['status']}">{data['status']}</span><br>
                    产出: {data['current_output']}/{data['target_output']}<br>
                    温度: {data['temperature']:.1f}°C | 振动: {data['vibration']:.1f}mm/s
                </div>
                {alert_html}
            </div>
            """, unsafe_allow_html=True)

    # 实时 OEE 趋势（模拟）
    st.markdown("---")
    st.subheader("OEE 实时趋势")

    # 生成历史趋势数据
    trend_data = []
    for t in range(20):
        timestamp = time.strftime("%H:%M:%S", time.localtime(time.time() - (20-t)*2))
        for eq in EQUIPMENTS:
            base = eq["base_oee"]
            noise = np.random.normal(0, 0.03)
            trend_data.append({
                "时间": timestamp,
                "设备": eq["equip"],
                "OEE": max(0, min(1, base + noise)),
            })

    df_trend = pd.DataFrame(trend_data)
    fig = px.line(df_trend, x="时间", y="OEE", color="设备",
                  template="plotly_dark", color_discrete_sequence=px.colors.qualitative.Set2)
    fig.add_hline(y=0.85, line_dash="dot", line_color="#00e676", annotation_text="目标 85%")
    fig.add_hline(y=0.60, line_dash="dot", line_color="#ff1744", annotation_text="警戒 60%")
    fig.update_layout(
        height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
        font={"color": "#b0bec5"}, yaxis_tickformat=".0%",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True)

    # 告警列表
    st.markdown("---")
    st.subheader("⚠️ 告警记录")
    if alerts:
        for a in alerts:
            st.markdown(f"""
            <div class="alert-critical">
                <b>🔴 {a['equipment']}</b> | {a['alert']} | OEE={a['oee']:.1%} | T={a['temperature']:.1f}°C | {a['timestamp']}
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-ok">✅ 所有设备运行正常</div>', unsafe_allow_html=True)


# ============================================================
# 页面2: OEE 总览
# ============================================================
elif page == "📈 OEE 总览":
    st.title("📈 OEE 总览看板")

    all_results = calc.calc_by_equipment()
    avg_oee = sum(r.oee for r in all_results) / len(all_results) if all_results else 0
    avg_avail = sum(r.availability for r in all_results) / len(all_results) if all_results else 0
    avg_perf = sum(r.performance for r in all_results) / len(all_results) if all_results else 0
    avg_qual = sum(r.quality for r in all_results) / len(all_results) if all_results else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        color = "🟢" if avg_oee >= 0.85 else "🟡" if avg_oee >= 0.60 else "🔴"
        st.metric(f"{color} OEE", f"{avg_oee:.1%}")
    with col2:
        st.metric("可用率 (A)", f"{avg_avail:.1%}")
    with col3:
        st.metric("性能率 (P)", f"{avg_perf:.1%}")
    with col4:
        st.metric("合格率 (Q)", f"{avg_qual:.1%}")

    st.markdown("---")

    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("设备 OEE 排名")
        df_equip = pd.DataFrame([{
            "设备": r.dimension, "OEE": r.oee,
            "可用率": r.availability, "性能率": r.performance, "合格率": r.quality,
        } for r in all_results]).sort_values("OEE")

        fig = px.bar(df_equip, x="OEE", y="设备", orientation="h",
                     color="OEE", color_continuous_scale=["#ff1744", "#ffab00", "#00e676"],
                     range_color=[0.5, 0.9])
        fig.update_layout(height=300, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                          font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("整体 OEE 仪表盘")
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=avg_oee * 100,
            title={"text": "OEE", "font": {"color": "#4fc3f7", "size": 20}},
            number={"suffix": "%", "font": {"color": "white", "size": 40}},
            gauge={
                "axis": {"range": [0, 100], "tickfont": {"color": "#78909c"}},
                "bar": {"color": "#00e5ff", "thickness": 0.3},
                "steps": [
                    {"range": [0, 60], "color": "#1a0000"},
                    {"range": [60, 85], "color": "#1a1a00"},
                    {"range": [85, 100], "color": "#001a00"},
                ],
                "threshold": {
                    "line": {"color": "#00e676", "width": 4},
                    "thickness": 0.8, "value": 85,
                }
            }
        ))
        fig.update_layout(height=300, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", font={"color": "white"})
        st.plotly_chart(fig, use_container_width=True)

    # 设备详情表
    st.subheader("设备详情")
    df_detail = pd.DataFrame([{
        "设备": r.dimension, "OEE": f"{r.oee:.1%}",
        "可用率": f"{r.availability:.1%}", "性能率": f"{r.performance:.1%}",
        "合格率": f"{r.quality:.1%}", "记录数": r.records,
        "故障时间": f"{r.failure_loss:.0f}min", "换型时间": f"{r.changeover_loss:.0f}min",
    } for r in all_results])
    st.dataframe(df_detail, use_container_width=True, hide_index=True)


# ============================================================
# 页面3: 六大损失分析
# ============================================================
elif page == "📉 六大损失分析":
    st.title("📉 六大损失分析")

    equip_filter = None if selected_equip == "全部" else selected_equip
    losses = calc.get_six_losses(equipment=equip_filter)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 🔴 可用率损失")
        for name in ["设备故障", "换型调整"]:
            info = losses[name]
            st.markdown(f"""
            <div style="background:#16213e;padding:14px;border-radius:10px;border-left:4px solid #ff1744;margin:8px 0;">
                <b style="color:#ff8a80;">{name}</b><br>
                <span style="font-size:24px;color:white;">{info['minutes']:.0f}</span>
                <span style="color:#78909c;"> min ({info['percentage']:.1%})</span>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        st.markdown("### 🟡 性能率损失")
        for name in ["短暂停机", "速度降低"]:
            info = losses[name]
            st.markdown(f"""
            <div style="background:#16213e;padding:14px;border-radius:10px;border-left:4px solid #ffab00;margin:8px 0;">
                <b style="color:#ffe082;">{name}</b><br>
                <span style="font-size:24px;color:white;">{info['minutes']:.0f}</span>
                <span style="color:#78909c;"> min ({info['percentage']:.1%})</span>
            </div>
            """, unsafe_allow_html=True)

    with col3:
        st.markdown("### 🟠 合格率损失")
        for name in ["过程缺陷", "启动损失"]:
            info = losses[name]
            st.markdown(f"""
            <div style="background:#16213e;padding:14px;border-radius:10px;border-left:4px solid #ff6d00;margin:8px 0;">
                <b style="color:#ffab91;">{name}</b><br>
                <span style="font-size:24px;color:white;">{info['count']}</span>
                <span style="color:#78909c;"> 件 ({info['percentage']:.1%})</span>
            </div>
            """, unsafe_allow_html=True)

    # 损失分布图
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("损失时间分布")
        loss_data = []
        for name, info in losses.items():
            if "minutes" in info and info["minutes"] > 0:
                loss_data.append({"损失类型": name, "时间(min)": info["minutes"]})
        if loss_data:
            df_loss = pd.DataFrame(loss_data)
            fig = px.pie(df_loss, values="时间(min)", names="损失类型",
                         color_discrete_sequence=["#ff1744", "#ff6d00", "#448aff", "#aa00ff"],
                         hole=0.4)
            fig.update_layout(height=350, template="plotly_dark",
                              paper_bgcolor="rgba(0,0,0,0)", font={"color": "#b0bec5"})
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("损失 Pareto 图")
        if loss_data:
            df_pareto = pd.DataFrame(loss_data).sort_values("时间(min)", ascending=False)
            col_name = "时间(min)"
            df_pareto["累计百分比"] = df_pareto[col_name].cumsum() / df_pareto[col_name].sum() * 100

            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(go.Bar(x=df_pareto["损失类型"], y=df_pareto["时间(min)"],
                                 marker_color="#448aff", name="损失时间"), secondary_y=False)
            fig.add_trace(go.Scatter(x=df_pareto["损失类型"], y=df_pareto["累计百分比"],
                                     mode="lines+markers", line=dict(color="#ff6d00", width=3),
                                     name="累计%"), secondary_y=True)
            fig.update_layout(height=350, template="plotly_dark",
                              paper_bgcolor="rgba(0,0,0,0)", font={"color": "#b0bec5"})
            st.plotly_chart(fig, use_container_width=True)


# ============================================================
# 页面4: 智能排产
# ============================================================
elif page == "📋 智能排产":
    st.title("📋 智能排产 - 规则 vs AI")

    jobs = create_sample_orders()

    st.subheader("待排工单")
    df_orders = pd.DataFrame([{
        "工单号": j.job_id, "产品": j.product, "数量": j.quantity,
        "交期": j.due_date, "优先级": "⭐" * j.priority, "工序数": len(j.operations),
    } for j in jobs])
    st.dataframe(df_orders, use_container_width=True, hide_index=True)

    st.markdown("---")

    greedy_results = schedule_greedy(jobs)
    ortools_results = schedule_with_ortools(jobs)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🔧 规则排产")
        df_g = pd.DataFrame([{"工单": r.job_id, "设备": r.equipment,
                              "开始": r.start_time, "结束": r.end_time,
                              "时长": f"{r.duration_minutes}min"} for r in greedy_results])
        st.dataframe(df_g, use_container_width=True, hide_index=True)

    with col2:
        st.subheader("🤖 AI 排产 (OR-Tools)")
        if ortools_results:
            df_o = pd.DataFrame([{"工单": r.job_id, "设备": r.equipment,
                                  "开始": r.start_time, "结束": r.end_time,
                                  "时长": f"{r.duration_minutes}min"} for r in ortools_results])
            st.dataframe(df_o, use_container_width=True, hide_index=True)

    # 甘特图
    st.markdown("---")
    st.subheader("📊 甘特图")
    colors = {"注塑机-01": "#ff1744", "注塑机-02": "#448aff",
              "组装机-01": "#00e676", "包装机-01": "#ffab00", "包装机-02": "#aa00ff"}

    fig = go.Figure()
    for r in greedy_results:
        sh, sm = map(int, r.start_time.split(":"))
        eh, em = map(int, r.end_time.split(":"))
        start_min = (sh - 8) * 60 + sm
        end_min = (eh - 8) * 60 + em
        fig.add_trace(go.Bar(
            x=[end_min - start_min], y=[f"规则-{r.equipment}"],
            base=[start_min], orientation="h",
            marker_color=colors.get(r.equipment, "#78909c"),
            text=f"{r.job_id}", textposition="inside", showlegend=False,
        ))

    if ortools_results:
        for r in ortools_results:
            sh, sm = map(int, r.start_time.split(":"))
            eh, em = map(int, r.end_time.split(":"))
            start_min = (sh - 8) * 60 + sm
            end_min = (eh - 8) * 60 + em
            fig.add_trace(go.Bar(
                x=[end_min - start_min], y=[f"AI-{r.equipment}"],
                base=[start_min], orientation="h",
                marker_color=colors.get(r.equipment, "#78909c"), opacity=0.6,
                text=f"{r.job_id}", textposition="inside", showlegend=False,
            ))

    fig.update_layout(height=400, template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                      xaxis_title="时间 (分钟, 从08:00开始)", font={"color": "#b0bec5"})
    st.plotly_chart(fig, use_container_width=True)

    # 对比
    g_makespan = max((int(r.end_time.split(":")[0]) - 8) * 60 + int(r.end_time.split(":")[1]) for r in greedy_results)
    if ortools_results:
        o_makespan = max((int(r.end_time.split(":")[0]) - 8) * 60 + int(r.end_time.split(":")[1]) for r in ortools_results)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("规则排产", f"{g_makespan} min")
        with col2:
            st.metric("AI 排产", f"{o_makespan} min")
        with col3:
            reduction = (1 - o_makespan / g_makespan)
            st.metric("Makespan 缩短", f"{reduction:.1%}", delta=f"-{g_makespan - o_makespan} min")


# ============================================================
# 页面5: 趋势分析
# ============================================================
elif page == "📈 趋势分析":
    st.title("📈 OEE 趋势分析")

    date_results = calc.calc_by_date()
    df_trend = pd.DataFrame([{
        "日期": r.dimension, "OEE": r.oee,
        "可用率": r.availability, "性能率": r.performance, "合格率": r.quality,
    } for r in date_results])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["OEE"],
                             mode="lines+markers", name="OEE",
                             line=dict(color="#00e5ff", width=3)))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["可用率"],
                             mode="lines", name="可用率",
                             line=dict(color="#00e676", width=1.5, dash="dash")))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["性能率"],
                             mode="lines", name="性能率",
                             line=dict(color="#ffab00", width=1.5, dash="dash")))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["合格率"],
                             mode="lines", name="合格率",
                             line=dict(color="#ff1744", width=1.5, dash="dash")))
    fig.add_hline(y=0.85, line_dash="dot", line_color="#00e676", annotation_text="目标 85%")

    fig.update_layout(height=450, template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                      yaxis_tickformat=".0%", font={"color": "#b0bec5"},
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("班次对比")
        shift_results = calc.calc_by_shift()
        df_shift = pd.DataFrame([{"班次": r.dimension, "OEE": r.oee} for r in shift_results])
        fig = px.bar(df_shift, x="班次", y="OEE", template="plotly_dark",
                     color="OEE", color_continuous_scale=["#ff1744", "#ffab00", "#00e676"])
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                          yaxis_tickformat=".0%", font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("产品对比")
        prod_results = calc.calc_by_product()
        df_prod = pd.DataFrame([{"产品": r.dimension, "OEE": r.oee} for r in prod_results])
        fig = px.bar(df_prod, x="产品", y="OEE", template="plotly_dark",
                     color="OEE", color_continuous_scale=["#ff1744", "#ffab00", "#00e676"])
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                          yaxis_tickformat=".0%", font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)


# ============================================================
# 页面6: 工业数据集
# ============================================================
elif page == "🔬 工业数据集":
    st.title("🔬 工业数据集分析")

    tab1, tab2 = st.tabs(["SECOM 半导体", "NASA C-MAPSS 涡轮发动机"])

    with tab1:
        st.subheader("SECOM 半导体制造数据集")
        st.markdown("**来源**: UCI Machine Learning Repository | **规模**: 1,567 样本, 590 特征")

        from data.industrial_datasets import load_secom_data
        secom = load_secom_data(cache_dir=os.path.join(os.path.dirname(__file__), "data", "cache"))

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("总样本", f"{len(secom):,}")
        with col2:
            normal = len(secom[secom["label"] == -1])
            st.metric("正常样本", f"{normal:,}")
        with col3:
            abnormal = len(secom[secom["label"] == 1])
            st.metric("异常样本", f"{abnormal:,}")

        # 异常率
        st.markdown(f"**异常率**: {abnormal/len(secom)*100:.1f}%")

        # 传感器分布
        st.subheader("关键传感器分布对比")
        sensor_cols = [c for c in secom.columns if c.startswith("sensor_")][:10]
        fig = make_subplots(rows=2, cols=5, subplot_titles=sensor_cols)
        for i, col in enumerate(sensor_cols):
            row = i // 5 + 1
            col_idx = i % 5 + 1
            normal_data = secom[secom["label"] == -1][col].dropna()
            abnormal_data = secom[secom["label"] == 1][col].dropna()
            fig.add_trace(go.Histogram(x=normal_data, name="正常", marker_color="#00e676",
                                        opacity=0.6, showlegend=(i == 0)), row=row, col=col_idx)
            fig.add_trace(go.Histogram(x=abnormal_data, name="异常", marker_color="#ff1744",
                                        opacity=0.6, showlegend=(i == 0)), row=row, col=col_idx)
        fig.update_layout(height=500, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("NASA C-MAPSS 涡轮发动机数据集")
        st.markdown("**来源**: NASA PCoE | **规模**: 100 台发动机, 21 传感器, 运行至故障")

        from data.industrial_datasets import load_cmapss_data
        cmapss = load_cmapss_data(cache_dir=os.path.join(os.path.dirname(__file__), "data", "cache"))

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("发动机数", f"{cmapss['engine_id'].nunique()}")
        with col2:
            st.metric("总记录", f"{len(cmapss):,}")
        with col3:
            st.metric("最大寿命", f"{cmapss.groupby('engine_id')['cycle'].max().max()} cycles")

        # RUL 分布
        st.subheader("剩余使用寿命 (RUL) 分布")
        fig = px.histogram(cmapss, x="rul", nbins=50, template="plotly_dark",
                           color_discrete_sequence=["#00e5ff"])
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                          xaxis_title="RUL (cycles)", font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)

        # 退化曲线
        st.subheader("典型发动机退化曲线")
        sample_engine = cmapss[cmapss["engine_id"] == 1]
        fig = go.Figure()
        for col in ["sensor_2", "sensor_3", "sensor_4", "sensor_7", "sensor_11", "sensor_15"]:
            if col in sample_engine.columns:
                fig.add_trace(go.Scatter(x=sample_engine["cycle"], y=sample_engine[col],
                                         mode="lines", name=col))
        fig.add_vline(x=sample_engine["rul"].max() * 0.2, line_dash="dot", line_color="#ff1744",
                      annotation_text="预警线")
        fig.update_layout(height=350, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0f1923",
                          xaxis_title="运行周期", font={"color": "#b0bec5"})
        st.plotly_chart(fig, use_container_width=True)

        # 故障模式
        if "fault_mode" in cmapss.columns:
            st.subheader("故障模式分布")
            fault_counts = cmapss.groupby("fault_mode")["engine_id"].nunique().reset_index()
            fault_counts.columns = ["故障模式", "发动机数"]
            fig = px.pie(fault_counts, values="发动机数", names="故障模式",
                         template="plotly_dark", hole=0.4,
                         color_discrete_sequence=["#ff1744", "#448aff", "#00e676"])
            fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", font={"color": "#b0bec5"})
            st.plotly_chart(fig, use_container_width=True)
