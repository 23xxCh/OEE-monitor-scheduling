"""
OEE 监控与智能排产 - Streamlit 看板
深色工业风格，实时数据展示
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "models"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "data"))

from models.oee_engine import OEECalculator
from models.scheduler import create_sample_orders, schedule_greedy, schedule_with_ortools

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="OEE 监控与智能排产系统",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 深色主题 CSS
st.markdown("""
<style>
    .stApp { background-color: #0f0f1a; }
    .main .block-container { padding-top: 1rem; }
    h1, h2, h3 { color: #4fc3f7 !important; }
    .stMetric { background-color: #1a1a2e; padding: 15px; border-radius: 10px; border: 1px solid #16213e; }
    .stMetric label { color: #90caf9 !important; }
    .stMetric [data-testid="stMetricValue"] { color: #ffffff !important; font-size: 28px !important; }
    div[data-testid="stSidebar"] { background-color: #1a1a2e; }
    .loss-card { background: #16213e; padding: 12px; border-radius: 8px; margin: 5px 0; border-left: 4px solid #e74c3c; }
    .gain-card { background: #16213e; padding: 12px; border-radius: 8px; margin: 5px 0; border-left: 4px solid #2ecc71; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 数据加载
# ============================================================
@st.cache_data
def load_data():
    data_path = os.path.join(os.path.dirname(__file__), "data", "production_data.csv")
    if not os.path.exists(data_path):
        st.info("首次运行，正在生成模拟数据...")
        from data.generate_data import generate_data
        generate_data(output_dir=os.path.join(os.path.dirname(__file__), "data"))
    return OEECalculator(data_path)


calc = load_data()

# ============================================================
# 侧边栏
# ============================================================
with st.sidebar:
    st.title("🏭 OEE 监控系统")
    st.markdown("---")
    page = st.radio("导航", ["📊 OEE 总览", "📉 六大损失分析", "📋 智能排产", "📈 趋势分析"])
    st.markdown("---")
    st.markdown("**设备筛选**")
    all_equips = list(set(r["equipment"] for r in calc.records))
    selected_equip = st.selectbox("选择设备", ["全部"] + all_equips)


# ============================================================
# 页面1: OEE 总览
# ============================================================
if page == "📊 OEE 总览":
    st.title("📊 OEE 总览看板")

    # 总体指标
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

    # 设备 OEE 排名
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("设备 OEE 排名")
        df_equip = pd.DataFrame([{
            "设备": r.dimension,
            "OEE": r.oee,
            "可用率": r.availability,
            "性能率": r.performance,
            "合格率": r.quality,
            "记录数": r.records,
        } for r in all_results])
        df_equip = df_equip.sort_values("OEE")

        fig = px.bar(df_equip, x="OEE", y="设备", orientation="h",
                     color="OEE", color_continuous_scale=["#e74c3c", "#f39c12", "#2ecc71"],
                     range_color=[0.5, 0.9])
        fig.update_layout(height=300, template="plotly_dark",
                          paper_bgcolor="#0f0f1a", plot_bgcolor="#1a1a2e")
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("产线 OEE 对比")
        line_results = calc.calc_by_line()
        df_line = pd.DataFrame([{
            "产线": r.dimension,
            "OEE": r.oee,
        } for r in line_results])

        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=avg_oee * 100,
            title={"text": "整体 OEE", "font": {"color": "white"}},
            number={"suffix": "%", "font": {"color": "white"}},
            gauge={
                "axis": {"range": [0, 100], "tickfont": {"color": "white"}},
                "bar": {"color": "#4fc3f7"},
                "steps": [
                    {"range": [0, 60], "color": "#e74c3c"},
                    {"range": [60, 85], "color": "#f39c12"},
                    {"range": [85, 100], "color": "#2ecc71"},
                ],
                "threshold": {
                    "line": {"color": "white", "width": 3},
                    "thickness": 0.8,
                    "value": 85,
                }
            }
        ))
        fig.update_layout(height=300, template="plotly_dark",
                          paper_bgcolor="#0f0f1a", font={"color": "white"})
        st.plotly_chart(fig, use_container_width=True)

    # 设备详情表
    st.subheader("设备详情")
    st.dataframe(df_equip, use_container_width=True, hide_index=True)


# ============================================================
# 页面2: 六大损失分析
# ============================================================
elif page == "📉 六大损失分析":
    st.title("📉 六大损失分析")

    equip_filter = None if selected_equip == "全部" else selected_equip
    losses = calc.get_six_losses(equipment=equip_filter)

    col1, col2, col3 = st.columns(3)

    # 可用率损失
    with col1:
        st.markdown("### 🔴 可用率损失")
        for name in ["设备故障", "换型调整"]:
            info = losses[name]
            st.markdown(f"""
            <div class="loss-card">
                <b>{name}</b><br>
                {info['minutes']:.0f} 分钟 ({info['percentage']:.1%})
            </div>
            """, unsafe_allow_html=True)

    # 性能率损失
    with col2:
        st.markdown("### 🟡 性能率损失")
        for name in ["短暂停机", "速度降低"]:
            info = losses[name]
            st.markdown(f"""
            <div class="loss-card">
                <b>{name}</b><br>
                {info['minutes']:.0f} 分钟 ({info['percentage']:.1%})
            </div>
            """, unsafe_allow_html=True)

    # 合格率损失
    with col3:
        st.markdown("### 🟠 合格率损失")
        for name in ["过程缺陷", "启动损失"]:
            info = losses[name]
            st.markdown(f"""
            <div class="loss-card">
                <b>{name}</b><br>
                {info['count']} 件 ({info['percentage']:.1%})
            </div>
            """, unsafe_allow_html=True)

    # 损失分布饼图
    st.markdown("---")
    st.subheader("损失时间分布")
    loss_data = []
    for name, info in losses.items():
        if "minutes" in info and info["minutes"] > 0:
            loss_data.append({"损失类型": name, "时间(min)": info["minutes"]})

    if loss_data:
        df_loss = pd.DataFrame(loss_data)
        fig = px.pie(df_loss, values="时间(min)", names="损失类型",
                     color_discrete_sequence=["#e74c3c", "#f39c12", "#3498db", "#9b59b6"])
        fig.update_layout(height=400, template="plotly_dark",
                          paper_bgcolor="#0f0f1a", font={"color": "white"})
        st.plotly_chart(fig, use_container_width=True)


# ============================================================
# 页面3: 智能排产
# ============================================================
elif page == "📋 智能排产":
    st.title("📋 智能排产 - 规则 vs AI")

    jobs = create_sample_orders()

    # 工单列表
    st.subheader("待排工单")
    df_orders = pd.DataFrame([{
        "工单号": j.job_id,
        "产品": j.product,
        "数量": j.quantity,
        "交期": j.due_date,
        "优先级": "⭐" * j.priority,
        "工序数": len(j.operations),
    } for j in jobs])
    st.dataframe(df_orders, use_container_width=True, hide_index=True)

    st.markdown("---")

    # 排产结果对比
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔧 规则排产（按优先级）")
        greedy_results = schedule_greedy(jobs)
        df_greedy = pd.DataFrame([{
            "工单": r.job_id,
            "产品": r.product,
            "设备": r.equipment,
            "开始": r.start_time,
            "结束": r.end_time,
            "时长": f"{r.duration_minutes}min",
        } for r in greedy_results])
        st.dataframe(df_greedy, use_container_width=True, hide_index=True)

    with col2:
        st.subheader("🤖 AI 排产（OR-Tools）")
        ortools_results = schedule_with_ortools(jobs)
        if ortools_results:
            df_ortools = pd.DataFrame([{
                "工单": r.job_id,
                "产品": r.product,
                "设备": r.equipment,
                "开始": r.start_time,
                "结束": r.end_time,
                "时长": f"{r.duration_minutes}min",
            } for r in ortools_results])
            st.dataframe(df_ortools, use_container_width=True, hide_index=True)
        else:
            st.warning("OR-Tools 未安装，显示贪心算法结果")

    # 甘特图
    st.markdown("---")
    st.subheader("📊 甘特图对比")

    fig = go.Figure()
    colors = {"注塑机-01": "#e74c3c", "注塑机-02": "#3498db",
              "组装机-01": "#2ecc71", "包装机-01": "#f39c12", "包装机-02": "#9b59b6"}

    for i, r in enumerate(greedy_results):
        sh, sm = map(int, r.start_time.split(":"))
        eh, em = map(int, r.end_time.split(":"))
        start_min = (sh - 8) * 60 + sm
        end_min = (eh - 8) * 60 + em
        fig.add_trace(go.Bar(
            x=[end_min - start_min], y=[f"规则-{r.equipment}"],
            base=[start_min], orientation="h",
            marker_color=colors.get(r.equipment, "#95a5a6"),
            text=f"{r.job_id}", textposition="inside",
            name=f"{r.job_id} (规则)", showlegend=False,
        ))

    if ortools_results:
        for i, r in enumerate(ortools_results):
            sh, sm = map(int, r.start_time.split(":"))
            eh, em = map(int, r.end_time.split(":"))
            start_min = (sh - 8) * 60 + sm
            end_min = (eh - 8) * 60 + em
            fig.add_trace(go.Bar(
                x=[end_min - start_min], y=[f"AI-{r.equipment}"],
                base=[start_min], orientation="h",
                marker_color=colors.get(r.equipment, "#95a5a6"),
                opacity=0.7,
                text=f"{r.job_id}", textposition="inside",
                name=f"{r.job_id} (AI)", showlegend=False,
            ))

    fig.update_layout(
        height=400, template="plotly_dark",
        paper_bgcolor="#0f0f1a", plot_bgcolor="#1a1a2e",
        xaxis_title="时间 (分钟, 从08:00开始)",
        barmode="stack",
    )
    st.plotly_chart(fig, use_container_width=True)

    # 对比汇总
    comparison = {"greedy": {"makespan": 0}, "ortools": {"makespan": 0}}
    for r in greedy_results:
        h, m = map(int, r.end_time.split(":"))
        end = (h - 8) * 60 + m
        comparison["greedy"]["makespan"] = max(comparison["greedy"]["makespan"], end)
    if ortools_results:
        for r in ortools_results:
            h, m = map(int, r.end_time.split(":"))
            end = (h - 8) * 60 + m
            comparison["ortools"]["makespan"] = max(comparison["ortools"]["makespan"], end)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("规则排产 Makespan", f"{comparison['greedy']['makespan']} min")
    with col2:
        if comparison["ortools"]["makespan"]:
            st.metric("AI 排产 Makespan", f"{comparison['ortools']['makespan']} min")
    with col3:
        if comparison["ortools"]["makespan"]:
            reduction = (1 - comparison["ortools"]["makespan"] / comparison["greedy"]["makespan"])
            st.metric("Makespan 缩短", f"{reduction:.1%}", delta=f"-{comparison['greedy']['makespan'] - comparison['ortools']['makespan']} min")


# ============================================================
# 页面4: 趋势分析
# ============================================================
elif page == "📈 趋势分析":
    st.title("📈 OEE 趋势分析")

    date_results = calc.calc_by_date()
    df_trend = pd.DataFrame([{
        "日期": r.dimension,
        "OEE": r.oee,
        "可用率": r.availability,
        "性能率": r.performance,
        "合格率": r.quality,
    } for r in date_results])

    # OEE 趋势线
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["OEE"],
                             mode="lines+markers", name="OEE",
                             line=dict(color="#4fc3f7", width=3)))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["可用率"],
                             mode="lines", name="可用率",
                             line=dict(color="#2ecc71", width=1, dash="dash")))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["性能率"],
                             mode="lines", name="性能率",
                             line=dict(color="#f39c12", width=1, dash="dash")))
    fig.add_trace(go.Scatter(x=df_trend["日期"], y=df_trend["合格率"],
                             mode="lines", name="合格率",
                             line=dict(color="#e74c3c", width=1, dash="dash")))
    # 85% 目标线
    fig.add_hline(y=0.85, line_dash="dot", line_color="white",
                  annotation_text="目标 85%", annotation_font_color="white")

    fig.update_layout(
        height=500, template="plotly_dark",
        paper_bgcolor="#0f0f1a", plot_bgcolor="#1a1a2e",
        yaxis_title="百分比", yaxis_tickformat=".0%",
        font={"color": "white"},
    )
    st.plotly_chart(fig, use_container_width=True)

    # 班次对比
    st.subheader("班次 OEE 对比")
    shift_results = calc.calc_by_shift()
    df_shift = pd.DataFrame([{
        "班次": r.dimension,
        "OEE": f"{r.oee:.1%}",
        "可用率": f"{r.availability:.1%}",
        "性能率": f"{r.performance:.1%}",
        "合格率": f"{r.quality:.1%}",
        "记录数": r.records,
    } for r in shift_results])
    st.dataframe(df_shift, use_container_width=True, hide_index=True)

    # 产品 OEE
    st.subheader("产品 OEE 对比")
    prod_results = calc.calc_by_product()
    df_prod = pd.DataFrame([{
        "产品": r.dimension,
        "OEE": r.oee,
        "可用率": r.availability,
        "性能率": r.performance,
        "合格率": r.quality,
    } for r in prod_results])

    fig = px.bar(df_prod, x="产品", y=["可用率", "性能率", "合格率"],
                 barmode="group", template="plotly_dark",
                 color_discrete_sequence=["#2ecc71", "#f39c12", "#e74c3c"])
    fig.update_layout(height=400, paper_bgcolor="#0f0f1a", plot_bgcolor="#1a1a2e",
                      yaxis_tickformat=".0%", font={"color": "white"})
    st.plotly_chart(fig, use_container_width=True)
