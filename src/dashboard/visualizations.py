"""
Author: Simran Gupta
Created by AI (ChatGPT) but reviewed and edited by Simran Gupta
"""
import streamlit as st
import plotly.graph_objects as go
import numpy as np
import os

VIDEO_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "mp4_output")
)


#create the timeline that shows recruitment and movement schedule (this is used in the dashboard)
def render_recruitment_movement_timeline():

    st.markdown("**Recruitment and movement schedule**")

    # show the ticks on the timeline
    ticks = list(range(14))

    # neutrophils recruitment happen every 2 ticks, for macrophage it's every 5 ticks
    neutrophil_recruitment = list(range(0, 14, 2))
    macrophage_recruitment = list(range(0, 14, 5))

    x = np.linspace(0, 13, 1000)

    # Neutrophils move twice per tick (movement)
    neutrophil_movement = (
        1.15 + 0.18 * np.sin(2 * np.pi * 2 * x)
    )

    # Macrophages move once per tick (movement)
    macrophage_movement = (
        0.45 + 0.18 * np.sin(2 * np.pi * x)
    )

    figure = go.Figure()

    figure.add_trace(go.Scatter(
        x=neutrophil_recruitment,
        y=[2.65] * len(neutrophil_recruitment),
        mode="markers",
        name="Neutrophil recruitment", #shown in blue in the legend
        marker=dict(
            color="#4385C5",
            size=12,
            symbol="circle"
        )
    ))

    figure.add_trace(go.Scatter(
        x=macrophage_recruitment,
        y=[2.15] * len(macrophage_recruitment),
        mode="markers",
        name="Macrophage recruitment", #shown in green in the legend
        marker=dict(
            color="#22A06B",
            size=12,
            symbol="circle"
        )
    ))

    figure.add_trace(go.Scatter(
        x=x,
        y=neutrophil_movement,
        mode="lines",
        name="Neutrophil movement: 2 times/tick", #shown in blue in the legend
        line=dict(color="#4385C5", width=2)
    ))

    figure.add_trace(go.Scatter(
        x=x,
        y=macrophage_movement,
        mode="lines",
        name="Macrophage movement: 1 time/tick", #shown in green in the legend
        line=dict(color="#22A06B", width=2)
    ))

    figure.update_layout(
        title="Recruitment Events and Movement Frequency", #title of the plot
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
                "Neutrophil recruitment", #labels on the y axis
                "Macrophage recruitment", #labels on the y axis
                "Neutrophil movement", #labels on the y axis
                "Macrophage movement" #labels on the y axis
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

#this creates the simulation video based on the selected parameters

def render_simulation_video(regime, pnr, pmr):

    st.subheader("Simulation Video") #header of the simulation video section
    st.write("Video Length: 4000 ticks")
    st.write(f"Cytokine regime: {regime}")
    st.write(f"PNR: {pnr:.3f}") #display selected PNR value
    st.write(f"PMR: {pmr:.2f}") #display selected PMR value

    path = os.path.join(
        VIDEO_DIR,
        f"{regime.lower()}_pnr{pnr:g}_pmr{pmr:g}.mp4"
    )

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    if os.path.exists(path):
        st.video(path)
    else:
        st.warning("Video not generated yet for this combination.") #display video otherwise this warning is shown