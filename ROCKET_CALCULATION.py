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
    - 发动机比冲单位为：秒，科学记数法可直接输入（例如 `5.97e24` 代表 $5.97 \\times 10^{24}$）
    - 各级“初始总质量”代表该级点火瞬间全箭初始总质量（不含已分离的下面级）
    - 各级“燃料质量”仅代表该级燃料罐加注的燃料质量（不含上面级的燃料）
    - 整流罩质量归入最后一级点火初始总质量，不计入最后一级干质量
    - 第一级可配置助推器，务必确保芯一级工作时长 ≥ 助推器工作时长
    - 同一级（芯级/助推器）发动机参数保持一致
    """)

# ========== 两栏布局：左侧输入参数，右侧显示结果 ==========
col_input, col_result = st.columns([1, 1])

# 初始化存储参数的列表
V = []  # 各级速度增量
detail_data = {
    "级数": [],
    "初始总质量 (kg)": [],
    "燃料质量 (kg)": [],
    "比冲 (s)": [],
    "喷气速度 (m/s)": [],
    "速度增量 (m/s)": [],
    "备注": []
}

with col_input:
    st.subheader("📡 星球参数")
    M = st.number_input("星球质量 M (kg)", value=5.97e24, format="%.4e")
    R = st.number_input("星球半径 R (m)", value=6371000.0, format="%.4e")
    g = G * M / R ** 2  # 表面重力加速度
    v_esc = math.sqrt(2 * G * M / R)  # 逃逸速度

    st.subheader("🛰️ 火箭参数")
    x = st.number_input("火箭级数", min_value=1, value=2, step=1, key="total_stage")

    # ========== 第一级火箭参数（支持助推器） ==========
    st.markdown(f"**第 1 级火箭**")
    n = st.number_input("助推器个数（自然数，0为无助推器）", min_value=0, value=0, step=1, key="booster_num")
    
    if n >= 1:
        # 带助推器的第一级输入
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("📌 芯一级参数")
            a_core = st.number_input("全箭初始总质量 (kg)", value=100000.0, format="%.2f", key="stage1_core_mass")
            b_core = st.number_input("芯一级燃料质量 (kg)", value=40000.0, format="%.2f", key="stage1_core_fuel")
            isp_core = st.number_input("芯一级比冲 (s)", value=300.0, format="%.2f", key="stage1_core_isp")
            f_core = st.number_input("芯一级推力 (N)", value=1000000.0, format="%.2f", key="stage1_core_thrust")
        
        with col2:
            st.markdown("📌 单个助推器参数")
            a_booster = st.number_input("单个助推器初始总质量 (kg)", value=10000.0, format="%.2f", key="stage1_booster_mass")
            b_booster = st.number_input("单个助推器燃料质量 (kg)", value=8000.0, format="%.2f", key="stage1_booster_fuel")
            isp_booster = st.number_input("助推器比冲 (s)", value=280.0, format="%.2f", key="stage1_booster_isp")
            f_booster = st.number_input("单个助推器推力 (N)", value=500000.0, format="%.2f", key="stage1_booster_thrust")
        
        # 第一级计算逻辑（带助推器）
        u_core = isp_core * g0  # 芯一级喷气速度
        u_booster = isp_booster * g0  # 助推器喷气速度
        
        dm_core = f_core / u_core  # 芯一级燃料流率
        t_core = b_core / dm_core  # 芯一级工作时长
        dm_booster = f_booster / u_booster  # 单个助推器燃料流率
        t_booster = b_booster / dm_booster  # 单个助推器工作时长

        # 验证助推器关机时间 ≤ 芯一级
        if t_booster > t_core:
            st.error("❌ 芯一级工作时长小于助推器，不符合要求！请调整参数")
        else:
            # 计算等效喷气速度和分阶段速度增量
            u_eq = (u_core * dm_core + n * u_booster * dm_booster) / (dm_core + n * dm_booster)
            delta_v1 = u_eq * math.log(a_core / (a_core - n * b_booster - t_booster * dm_core))
            a2 = a_core - n * a_booster - t_booster * dm_core  # 助推器分离后剩余质量
            b2 = b_core - t_booster * dm_core  # 芯一级剩余燃料
            delta_v2 = u_core * math.log(a2 / (a2 - b2))
            delta_v_total = delta_v1 + delta_v2
            V.append(delta_v_total)

            # 填充第一级详细数据
            detail_data["级数"].append("第 1 级（芯级+助推器）")
            detail_data["初始总质量 (kg)"].append(a_core)
            detail_data["燃料质量 (kg)"].append(b_core + n * b_booster)
            detail_data["比冲 (s)"].append(f"芯级{isp_core}/助推器{isp_booster}")
            detail_data["喷气速度 (m/s)"].append(f"芯级{round(u_core,2)}/助推器{round(u_booster,2)}")
            detail_data["速度增量 (m/s)"].append(round(delta_v_total, 2))
            detail_data["备注"].append(f"助推器{n}个，分两阶段加速")
    
    else:
        # 无助推器的第一级输入
        col1, col2, col3 = st.columns(3)
        with col1:
            a = st.number_input("初始总质量 (kg)", value=100000.0, format="%.2f", key="stage1_mass")
        with col2:
            b = st.number_input("燃料质量 (kg)", value=80000.0, format="%.2f", key="stage1_fuel")
        with col3:
            isp = st.number_input("比冲 (s)", value=300.0, format="%.2f", key="stage1_isp")
        
        # 第一级计算逻辑（无助推器）
        u = isp * g0
        delta_v = u * math.log(a / (a - b))
        V.append(delta_v)

        # 填充第一级详细数据
        detail_data["级数"].append("第 1 级（无助推器）")
        detail_data["初始总质量 (kg)"].append(a)
        detail_data["燃料质量 (kg)"].append(b)
        detail_data["比冲 (s)"].append(round(isp, 2))
        detail_data["喷气速度 (m/s)"].append(round(u, 2))
        detail_data["速度增量 (m/s)"].append(round(delta_v, 2))
        detail_data["备注"].append("无助推器")

    # ========== 第2~x级火箭参数（常规） ==========
    for i in range(2, x+1):
        st.markdown(f"**第 {i} 级火箭**")
        col1, col2, col3 = st.columns(3)
        with col1:
            a = st.number_input(f"初始总质量 (kg)", value=20000.0, format="%.2f", key=f"stage{i}_mass")
        with col2:
            b = st.number_input(f"燃料质量 (kg)", value=15000.0, format="%.2f", key=f"stage{i}_fuel")
        with col3:
            isp = st.number_input(f"比冲 (s)", value=320.0, format="%.2f", key=f"stage{i}_isp")
        
        # 计算当前级速度增量
        u = isp * g0
        delta_v = u * math.log(a / (a - b))
        V.append(delta_v)

        # 填充详细数据
        detail_data["级数"].append(f"第 {i} 级")
        detail_data["初始总质量 (kg)"].append(a)
        detail_data["燃料质量 (kg)"].append(b)
        detail_data["比冲 (s)"].append(round(isp, 2))
        detail_data["喷气速度 (m/s)"].append(round(u, 2))
        detail_data["速度增量 (m/s)"].append(round(delta_v, 2))
        detail_data["备注"].append("常规级数")

# ========== 结果计算与展示 ==========
with col_result:
    st.subheader("📊 核心计算结果")
    v_total = sum(V) if V else 0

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
        if denominator <= 0:
            st.error("❌ 无法入轨，速度不足")
        else:
            r = 1 / denominator
            h = r - R
            if r < R:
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
    # 构造表格并展示
    if detail_data["级数"]:
        df = pd.DataFrame(detail_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.warning("⚠️ 请先输入完整的火箭参数")
