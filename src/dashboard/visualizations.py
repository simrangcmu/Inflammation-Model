import streamlit as st
import plotly.graph_objects as go
import numpy as np
import os

VIDEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "videos")

from active_neutrophils import Neutrophil
from apoptotic_neutrophils import ApoptoticNeutrophil
from macrophage import Macrophage


# --------------------------------------------------
# POPULATION METRICS
# --------------------------------------------------

def render_population_metrics(sim):

    active = sim.grid.get_agents_by_type(Neutrophil)

    apoptotic = sim.grid.get_agents_by_type(
        ApoptoticNeutrophil
    )

    macrophages = sim.grid.get_agents_by_type(Macrophage)

    col1, col2, col3 = st.columns(3)

    col1.metric("Active neutrophils", len(active))
    col2.metric("Apoptotic neutrophils", len(apoptotic))
    col3.metric("Macrophages", len(macrophages))



# --------------------------------------------------
# INFLAMMATION STATE
# --------------------------------------------------

def render_inflammation_state(history):
    st.subheader("Inflammation State")

    c_values = history["mean_c"]
    g_values = history["mean_g"]

    if len(c_values) < 20:
        st.info("Run the simulation for more ticks to determine the inflammation state.")
        return

    # Examine the most recent 20 simulation observations
    recent_c = np.array(c_values[-20:])
    recent_g = np.array(g_values[-20:])

    # Calculate the average concentrations
    mean_c = np.mean(recent_c)
    mean_g = np.mean(recent_g)

    # Measure how much pro-inflammatory concentration changes
    variation_c = np.std(recent_c)

    # Determine the current state
    if variation_c > 0.1 * abs(mean_c):
        state = "Oscillatory"
    elif mean_c > 0.4 and mean_g < mean_c:
        state = "Chronic"
    else:
        state = "Stable / Resolved"

    # Assign a color to each state
    state_colors = {
        "Stable / Resolved": "#22C55E",
        "Oscillatory": "#F59E0B",
        "Chronic": "#EF4444"
    }

    color = state_colors[state]

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:9px;">
            <span style="
                height:12px;
                width:12px;
                background-color:{color};
                border-radius:50%;
                display:inline-block;
            "></span>
            <span style="font-size:16px; font-weight:600;">
                {state}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )

def render_recruitment_movement_timeline():

    st.markdown("**Recruitment and movement schedule**")

    # Simulation ticks shown on the timeline
    ticks = list(range(14))

    # Recruitment occurs at these ticks
    neutrophil_recruitment = list(range(0, 14, 2))
    macrophage_recruitment = list(range(0, 14, 5))

    # Smooth curves illustrating movement frequency
    x = np.linspace(0, 13, 1000)

    # Neutrophils move twice per tick
    neutrophil_movement = (
        1.15 + 0.18 * np.sin(2 * np.pi * 2 * x)
    )

    # Macrophages move once per tick
    macrophage_movement = (
        0.45 + 0.18 * np.sin(2 * np.pi * x)
    )

    figure = go.Figure()

    # Neutrophil recruitment markers
    figure.add_trace(go.Scatter(
        x=neutrophil_recruitment,
        y=[2.65] * len(neutrophil_recruitment),
        mode="markers",
        name="Neutrophil recruitment",
        marker=dict(
            color="#4385C5",
            size=12,
            symbol="circle"
        )
    ))

    # Macrophage recruitment markers
    figure.add_trace(go.Scatter(
        x=macrophage_recruitment,
        y=[2.15] * len(macrophage_recruitment),
        mode="markers",
        name="Macrophage recruitment",
        marker=dict(
            color="#22A06B",
            size=12,
            symbol="circle"
        )
    ))

    # Neutrophil movement curve
    figure.add_trace(go.Scatter(
        x=x,
        y=neutrophil_movement,
        mode="lines",
        name="Neutrophil movement: 2 times/tick",
        line=dict(color="#4385C5", width=2)
    ))

    # Macrophage movement curve
    figure.add_trace(go.Scatter(
        x=x,
        y=macrophage_movement,
        mode="lines",
        name="Macrophage movement: 1 time/tick",
        line=dict(color="#22A06B", width=2)
    ))

    figure.update_layout(
        title="Recruitment Events and Movement Frequency",
        height=480,
        margin=dict(l=175, r=25, t=65, b=65),
        xaxis=dict(
            title="Simulation time (ticks)",
            tickmode="array",
            tickvals=ticks,
            ticktext=[str(tick) for tick in ticks],
            range=[-0.3, 13.3],
            showgrid=True,
            gridcolor="rgba(128,128,128,0.2)"
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=[2.65, 2.15, 1.15, 0.45],
            ticktext=[
                "Neutrophil recruitment",
                "Macrophage recruitment",
                "Neutrophil movement",
                "Macrophage movement"
            ],
            range=[0, 3],
            showgrid=False,
            zeroline=False
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        )
    )

    st.plotly_chart(figure, use_container_width=True)

# --------------------------------------------------
# SIMULATION VIDEO
# --------------------------------------------------

def render_simulation_video(regime, pnr, pmr):

    st.subheader("Simulation Video")

    st.write(f"Cytokine regime: {regime}")
    st.write(f"PNR: {pnr:.2f}")
    st.write(f"PMR: {pmr:.2f}")

    path = os.path.join(
        VIDEO_DIR,
        f"{regime.lower()}_pnr{pnr:.2f}_pmr{pmr:.2f}.mp4"
    )

    if os.path.exists(path):
        st.video(path)
    else:
        st.warning("Video not generated yet for this combination.")