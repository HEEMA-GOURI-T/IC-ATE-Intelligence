import io
import sqlite3
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1]))
from core import engine, stdf

st.set_page_config(page_title="IC-ATE Intelligence", layout="wide")
st.title("IC-ATE Intelligence")
source = st.sidebar.radio("Data source", ["Simulated", "Upload file"])
if source == "Simulated":
    wafers = st.sidebar.slider("Wafers", 2, 25, 10)
    temp = st.sidebar.selectbox("Temperature (°C)", [25, -40, 85, 125])
    seed = st.sidebar.number_input("Seed", 0, 9999, 1)
    df = st.cache_data(engine.generate)(wafers=wafers, temp=temp, seed=seed)
else:
    up = st.sidebar.file_uploader("STDF, CSV or Excel", type=["stdf", "std", "csv", "xlsx"])
    if not up:
        st.info("Upload a file. CSV and Excel need: wafer,x,y,attempt,test_id,name,unit,category,value,lsl,usl")
        st.stop()
    try:
        if up.name.lower().endswith((".stdf", ".std")):
            df, records = stdf.read(up)
            st.sidebar.write("Records by type/subtype", records)
        else:
            df = pd.read_csv(up) if up.name.endswith(".csv") else pd.read_excel(up)
        need = {"wafer", "x", "y", "attempt", "test_id", "name", "unit", "category", "value", "lsl", "usl"}
        if df.empty or need - set(df.columns):
            raise ValueError(f"No usable rows or missing columns: {sorted(need - set(df.columns))}")
        df = df.astype({"value": float, "lsl": float, "usl": float, "test_id": str})
    except Exception as error:
        st.error(f"Could not read file: {error}")
        st.stop()

st.caption("SIMULATED data with illustrative limits" if source == "Simulated" else f"IMPORTED file: {up.name}")
data, d = engine.check(df), st.cache_data(engine.dies)(df)
last, y = engine.final(d), engine.yields(d)
for col, (label, val) in zip(st.columns(4), [("Dies", y["dies"]), ("First-pass yield", f"{y['first_pass']:.1f}%"),
                             ("Final yield", f"{y['final']:.1f}%"), ("Failing dies", int((last.bin != 1).sum()))]):
    col.metric(label, val)

t_yield, t_wafer, t_param, t_spc, t_temp, t_export = st.tabs(
    ["Yield and Pareto", "Wafer map", "Parameters", "SPC", "Temperature", "Export"])
with t_yield:
    per = last.assign(ok=last.bin == 1).groupby("wafer").ok.mean().mul(100)
    st.plotly_chart(px.bar(per, labels={"value": "Yield %"}, title="Final yield by wafer"))
    fails = data[data.fail].groupby("name").size().sort_values(ascending=False)
    if len(fails):
        fig = go.Figure([go.Bar(x=fails.index, y=fails.values, name="Failures"),
                         go.Scatter(x=fails.index, y=fails.cumsum() / fails.sum() * 100, yaxis="y2", name="Cumulative %")])
        fig.update_layout(title="Failure Pareto (failed measurements)", yaxis2=dict(overlaying="y", side="right", range=[0, 105]))
        st.plotly_chart(fig)
with t_wafer:
    w = st.selectbox("Wafer", sorted(last.wafer.unique()))
    m = last[(last.wafer == w) & (last.x != -1)].assign(status=lambda t: t.bin.map(engine.BIN_NAMES))
    fig = px.scatter(m, x="x", y="y", color="status", color_discrete_map={"pass": "#22c55e"})
    fig.update_traces(marker=dict(symbol="square", size=14))
    fig.update_yaxes(scaleanchor="x")
    st.plotly_chart(fig)
    if len(m):
        pick = st.selectbox("Die (x, y)", list(zip(m.x, m.y)))
        st.dataframe(data[(data.wafer == w) & (data.x == pick[0]) & (data.y == pick[1])])
names = dict(data[["test_id", "name"]].drop_duplicates().values)
with t_param:
    tid = st.selectbox("Test", list(names), format_func=lambda i: f"{i} {names[i]}")
    sel = data[(data.test_id == tid) & data.valid]
    if len(sel):
        lsl, usl = sel.lsl.iloc[0], sel.usl.iloc[0]
        fig = px.histogram(sel, x="value", nbins=50)
        for lim in (lsl, usl):
            if pd.notna(lim):
                fig.add_vline(x=lim, line_color="red")
        st.plotly_chart(fig)
        st.write(sel.value.describe())
        cap = engine.capability(sel.value, lsl, usl)
        st.write(cap or "Capability not calculated (need n ≥ 30, variation and limits).")
        st.caption("Device-level Pp/Ppk with overall sigma; assumes normality and is not a validated Cpk.")
    wide = data.pivot_table(index=["wafer", "x", "y", "attempt"], columns="name", values="value")
    st.plotly_chart(px.imshow(wide.corr(), zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Pearson correlation"))
with t_spc:
    means = data[(data.test_id == tid) & data.valid].groupby("wafer").value.mean()
    if len(means) > 1:
        lcl, cl, ucl = engine.imr_limits(means)
        fig = px.line(means, markers=True, title=f"Individuals chart of wafer means: {names[tid]}")
        for level in (lcl, cl, ucl):
            fig.add_hline(y=level, line_dash="dash")
        st.plotly_chart(fig)
        st.write("Out of control:", list(means[(means < lcl) | (means > ucl)].index) or "none")
        st.caption("Test is chosen on the Parameters tab. Assumes wafer order is time order.")
    else:
        st.info("SPC needs at least two wafers.")
with t_temp:
    if source != "Simulated":
        st.info("Temperature comparison is available for simulated data only.")
    elif st.button("Compare -40, 25, 85 and 125 °C"):
        rows = [{"temp": t, "yield": engine.yields(engine.dies(engine.generate(wafers, temp=t, seed=seed)))["final"]}
                for t in engine.SPEC["temperature_points_C"]]
        st.plotly_chart(px.line(pd.DataFrame(rows), x="temp", y="yield", markers=True))
with t_export:
    st.download_button("Measurements CSV", data.to_csv(index=False), "measurements.csv")
    book = io.BytesIO()
    with pd.ExcelWriter(book) as xl:
        pd.DataFrame([{**y, "source": source}]).to_excel(xl, sheet_name="summary", index=False)
        d.to_excel(xl, sheet_name="dies", index=False)
    st.download_button("Excel report", book.getvalue(), "report.xlsx")
    if st.button("Save to SQLite"):
        with sqlite3.connect("icate.db") as db:
            data.assign(source=source).to_sql("measurements", db, if_exists="replace", index=False)
        st.success("Saved to icate.db")
