import io
import tempfile
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from earthwork import GridConfig, Calculator, Importer, Exporter
from earthwork.errors import ValidationError, ImportError, ExportError

st.set_page_config(page_title="方格网土方计算", page_icon="⛏️", layout="wide")
st.title("⛏️ 方格网土方工程量计算工具")

# ── 侧边栏：参数输入 ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("方格网参数")
    rows = st.number_input("角点行数", min_value=2, max_value=100, value=4)
    cols = st.number_input("角点列数", min_value=2, max_value=100, value=4)
    grid_size = st.number_input("方格边长（米）", min_value=0.1, max_value=1000.0, value=10.0, step=0.1)

    st.divider()
    st.subheader("下载导入模板")
    template_bytes = Importer().get_template_bytes(rows=int(rows), cols=int(cols))
    st.download_button(
        label="📥 下载 Excel 模板",
        data=template_bytes,
        file_name="import_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.caption("模板含两个 sheet：自然高程 / 设计高程，按方格网尺寸填写数值即可。")

# ── 主区域：文件上传 ──────────────────────────────────────────────────────────
uploaded = st.file_uploader("上传高程数据文件（Excel，含自然高程和设计高程两个 sheet）", type=["xlsx"])

if uploaded:
    try:
        config = GridConfig(rows=int(rows), cols=int(cols), grid_size=float(grid_size))
    except ValidationError as e:
        st.error("参数错误：\n" + "\n".join(e.errors))
        st.stop()

    # 写入临时文件供 Importer 解析
    suffix = os.path.splitext(uploaded.name)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.read())
        tmp_path = tmp.name

    try:
        elevation = Importer().parse_file(tmp_path, config)
    except ImportError as e:
        st.error("文件解析错误：\n" + "\n".join(e.errors))
        os.unlink(tmp_path)
        st.stop()
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

    try:
        result = Calculator(config).compute_grid(elevation.natural, elevation.design)
    except ValidationError as e:
        st.error("数据校验错误：\n" + "\n".join(e.errors))
        st.stop()

    # ── 汇总指标 ──────────────────────────────────────────────────────────────
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("总挖方量", f"{result.total_cut:,.3f} m³")
    c2.metric("总填方量", f"{result.total_fill:,.3f} m³")
    c3.metric("挖填差", f"{result.total_cut - result.total_fill:,.3f} m³")

    # ── 施工高度热力图 ────────────────────────────────────────────────────────
    st.subheader("施工高度分布（正值=填方，负值=挖方）")
    wh = result.working_heights
    fig = go.Figure(go.Heatmap(
        z=wh,
        colorscale=[
            [0.0, "#d73027"],   # 深红 = 大挖方
            [0.5, "#ffffbf"],   # 黄 = 零线
            [1.0, "#1a9850"],   # 深绿 = 大填方
        ],
        zmid=0,
        colorbar=dict(title="施工高度 (m)"),
        hovertemplate="行 %{y}，列 %{x}<br>施工高度：%{z:.3f} m<extra></extra>",
    ))
    fig.update_layout(
        xaxis_title="列索引",
        yaxis_title="行索引",
        yaxis=dict(autorange="reversed"),
        height=400,
        margin=dict(l=40, r=40, t=20, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── 各方格明细表 ──────────────────────────────────────────────────────────
    st.subheader("各方格明细")
    df_cells = pd.DataFrame([
        {"方格行": c.row, "方格列": c.col,
         "挖方量 (m³)": f"{c.cut_volume:,.3f}",
         "填方量 (m³)": f"{c.fill_volume:,.3f}"}
        for c in result.cells
    ])
    st.dataframe(df_cells, use_container_width=True, hide_index=True)

    # ── 导出 ──────────────────────────────────────────────────────────────────
    st.subheader("导出结果")
    col_csv, col_json = st.columns(2)

    with col_csv:
        buf = io.StringIO()
        import csv as _csv
        writer = _csv.writer(buf)
        writer.writerow([f"# timestamp={result.timestamp.isoformat()}"])
        writer.writerow([f"# rows={config.rows}", f"cols={config.cols}", f"grid_size={config.grid_size}"])
        writer.writerow(["row", "col", "cut_volume", "fill_volume"])
        for cell in result.cells:
            writer.writerow([cell.row, cell.col, cell.cut_volume, cell.fill_volume])
        st.download_button("📤 下载 CSV 结果", buf.getvalue().encode("utf-8"),
                           file_name="earthwork_result.csv", mime="text/csv")

    with col_json:
        import json as _json
        data = {
            "timestamp": result.timestamp.isoformat(),
            "config": {"rows": config.rows, "cols": config.cols, "grid_size": config.grid_size},
            "working_heights": result.working_heights,
            "cells": [{"row": c.row, "col": c.col,
                        "cut_volume": c.cut_volume, "fill_volume": c.fill_volume}
                       for c in result.cells],
            "total_cut": result.total_cut,
            "total_fill": result.total_fill,
        }
        st.download_button("📤 下载 JSON 结果", _json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
                           file_name="earthwork_result.json", mime="application/json")

else:
    st.info("请在左侧设置方格网参数，然后下载模板填写数据后上传。\n\n模板是一个 Excel 文件，包含两个 sheet：**自然高程** 和 **设计高程**，按方格网行列位置填入高程值即可。")
