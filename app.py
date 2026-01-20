import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# -------------------------------------------------
# Page setup
# -------------------------------------------------
st.set_page_config(page_title="MACC App", layout="wide")
st.title("Marginal Abatement Cost Curve (MACC)")
st.caption("True MACC: width = abatement, height = cost (negative costs supported)")

# -------------------------------------------------
# Default input data (A–F)
# -------------------------------------------------
default_data = pd.DataFrame({
    "Measure": list("ABCDEF"),
    "Abatement (tCO2)": [1200, 800, 1500, 600, 900, 500],
    "Cost (USD/tCO2)": [-35, -10, 8, 22, 45, 80],
})

left, right = st.columns([1.2, 0.8])

# -------------------------------------------------
# INPUT TABLE
# -------------------------------------------------
with left:
    st.subheader("Input data")
    df = st.data_editor(
        default_data,
        num_rows="fixed",
        use_container_width=True,
        hide_index=True
    )

    sort_by_cost = st.checkbox("Sort by cost (classic MACC)", value=True)

    # Validation
    if (df["Abatement (tCO2)"] <= 0).any():
        st.error("Abatement values must be greater than zero.")
        st.stop()

    # Sort if selected
    plot_df = df.copy()
    if sort_by_cost:
        plot_df = plot_df.sort_values("Cost (USD/tCO2)").reset_index(drop=True)

    # Cumulative abatement
    plot_df["Start"] = plot_df["Abatement (tCO2)"].cumsum() - plot_df["Abatement (tCO2)"]
    plot_df["End"] = plot_df["Abatement (tCO2)"].cumsum()

    st.subheader("Computed MACC table")
    st.dataframe(
        plot_df[["Measure", "Abatement (tCO2)", "Cost (USD/tCO2)", "Start", "End"]],
        use_container_width=True,
        hide_index=True
    )

    # Download CSV
    csv = plot_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download data (CSV)",
        csv,
        "macc_data.csv",
        "text/csv"
    )

# -------------------------------------------------
# MACC PLOT
# -------------------------------------------------
with right:
    st.subheader("MACC Curve")

    fig, ax = plt.subplots(figsize=(9, 5))

    positive_costs = plot_df.loc[plot_df["Cost (USD/tCO2)"] > 0, "Cost (USD/tCO2)"]
    max_positive = positive_costs.max() if not positive_costs.empty else 1

    def color_for_cost(cost):
        if cost < 0:
            return "#2ca02c"   # green
        elif cost == 0:
            return "#7f7f7f"   # grey
        else:
            t = min(cost / max_positive, 1)
            return (1, 0.5 * (1 - t), 0.1)  # orange → red gradient

    for _, row in plot_df.iterrows():
        x0 = row["Start"]
        width = row["Abatement (tCO2)"]
        cost = row["Cost (USD/tCO2)"]

        y0 = 0 if cost >= 0 else cost
        height = abs(cost)

        rect = Rectangle(
            (x0, y0),
            width,
            height,
            facecolor=color_for_cost(cost),
            edgecolor="black",
            linewidth=0.8
        )
        ax.add_patch(rect)

        # Measure label
        ax.text(
            x0 + width / 2,
            y0 + height / 2,
            row["Measure"],
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            color="white" if cost > 0 else "black"
        )

        # Cost label
        ax.text(
            x0 + width / 2,
            cost + (3 if cost >= 0 else -3),
            f"{int(cost)}",
            ha="center",
            va="bottom" if cost >= 0 else "top",
            fontsize=9
        )

    ax.axhline(0, color="black", linewidth=1)
    ax.set_xlabel("Cumulative abatement (tCO2)")
    ax.set_ylabel("Cost (USD/tCO2)")
    ax.set_title("Marginal Abatement Cost Curve")

    total_abate = plot_df["End"].iloc[-1]
    ax.set_xlim(0, total_abate * 1.02)

    min_cost = plot_df["Cost (USD/tCO2)"].min()
    max_cost = plot_df["Cost (USD/tCO2)"].max()
    ax.set_ylim(min(0, min_cost) - 10, max(0, max_cost) + 10)

    ax.grid(axis="y", linestyle="--", alpha=0.5)

    st.pyplot(fig)

    # Download PNG
    import io
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight")
    st.download_button(
        "Download chart (PNG)",
        buf.getvalue(),
        "macc_curve.png",
        "image/png"
    )
