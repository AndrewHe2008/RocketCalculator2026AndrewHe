import math
import streamlit as st
import pandas as pd

# ========== 页面基础配置 ==========
st.set_page_config(page_title="多级火箭轨道计算器", layout="wide")
st.title("🚀 多级火箭理想轨道计算器")

# ========== 物理常量 ==========
G = 6.6743 * 10 ** (-11)
g0 = 9.8  # 标准重力加速度，用于比冲换算

# ========== 使用说明 ==========
with st.expander("📖 使用说明"):
    st.markdown("""
    - 本程序所有数据均采用国际单位制基本单位
    - 发动机比冲单位为：秒
    - 科学记数法可直接输入，例如 `5.97e24` 代表 $5.97 \\times 10^{24}$
    - 各级“初始总质量”代表该级点火瞬间全箭初始总质量（不含已分离的下面级）
    - 各级“燃料质量”仅代表该级燃料罐加注的燃料质量（不含上面级的燃料）
    - 整流罩质量归入最后一级点火初始总质量，不计入最后一级干质量
    - 同一级火箭发动机参数保持一致
    """)

# ========== 两栏布局：左侧输入参数，右侧显示结果 ==========
col_input, col_result = st.columns([1, 1])

with col_input:
    st.subheader("📡 星球参数")
    M = st.number_input("星球质量 M (kg)", value=5.97e24, format="%.4e")
    R = st.number_input("星球半径 R (m)", value=6371000.0, format="%.4e")
    g = G * M / R ** 2

    st.subheader("🛰️ 火箭参数")
    x = st.number_input("火箭级数", min_value=1, value=2, step=1)

    # 初始化列表
    A = []  # 各级点火初始总质量
    B = []  # 各级抛离前干质量
    I = []  # 各级发动机比冲
    U = []  # 各级燃料喷射速度
    V = []  # 各级齐奥尔科夫斯基速度增量

    # 根据级数动态生成输入框
    for i in range(x):
        st.markdown(f"**第 {i+1} 级火箭**")
        col1, col2, col3 = st.columns(3)
        with col1:
            a = st.number_input(f"初始总质量 (kg)", key=f"mass_{i}", value=100000.0, format="%.2f")
        with col2:
            fuel_mass = st.number_input(f"燃料质量 (kg)", key=f"fuel_{i}", value=80000.0, format="%.2f")
        with col3:
            Isp = st.number_input(f"比冲 (s)", key=f"isp_{i}", value=300.0, format="%.2f")

        A.append(a)
        B.append(a - fuel_mass)
        I.append(Isp)
        ve = Isp * g0
        U.append(ve)
        dv = ve * math.log(a / (a - fuel_mass))
        V.append(dv)

# ========== 结果计算与展示 ==========
with col_result:
    st.subheader("📊 计算结果")

    v_total = sum(V)
    v_esc = math.sqrt(2 * G * M / R)  # 星球逃逸速度

    # 核心指标卡片
    col_g, col_dv, col_esc = st.columns(3)
    with col_g:
        st.metric("表面重力加速度 g", f"{g:.4f} m/s²")
    with col_dv:
        st.metric("总理想速度增量", f"{v_total:.2f} m/s")
    with col_esc:
        st.metric("星球逃逸速度", f"{v_esc:.2f} m/s")

    st.divider()

    # 飞行状态判断
    if v_total >= v_esc * (1 - 1e-9):
        if abs(v_total - v_esc) / v_esc < 1e-9:
            st.success("✅ 恰好达到该星球逃逸速度")
        else:
            st.success("✅ 可以达到该星球逃逸速度")
    else:
        denominator = 2 / R - v_total ** 2 / (G * M)
        r = 1 / denominator
        h = r - R

        if r > 0 and r < R:
            st.error("❌ 无法入轨，速度不足")
        else:
            st.info("🛰️ 可进入环绕轨道")
            col_r, col_h = st.columns(2)
            with col_r:
                st.metric("最大理想轨道半径", f"{r:.2f} m")
            with col_h:
                st.metric("最大理想轨道高度", f"{h:.2f} m")

    st.divider()
    st.subheader("🔍 各级详细参数")
    # 构造表格，级数从1开始编号，隐藏原生0起始索引
    detail_data = {
        "级数": [f"第 {i+1} 级" for i in range(x)],
        "点火初始总质量 (kg)": A,
        "抛离前干质量 (kg)": B,
        "燃料喷射速度 (m/s)": [round(u, 2) for u in U],
        "速度增量 (m/s)": [round(dv, 2) for dv in V]
    }
    df = pd.DataFrame(detail_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
