
import streamlit as st
import numpy as np


# --------------------------------------------------
# SIMULATION SETTINGS
# --------------------------------------------------

MAX_TICKS = 12000

PNR_VALUES = [0.01, 0.02, 0.04]
PMR_VALUES = [0.01, 0.04, 0.16]


# --------------------------------------------------
# INITIALIZE SIMULATION
# --------------------------------------------------

def initialize_simulation(create_simulation):
    """Create the initial simulation and initialize its history."""

    if "simulation" not in st.session_state:
        st.session_state.simulation = create_simulation(
            pnr=0.02,
            pmr=0.04
        )

    if "inflammation_history" not in st.session_state:
        reset_history(st.session_state.simulation)


# --------------------------------------------------
# SIMULATION HISTORY
# --------------------------------------------------

def reset_history(sim):
    """Start a new time series for a simulation."""

    mean_c = float(np.mean(sim.environment[0]))
    mean_g = float(np.mean(sim.environment[1]))

    st.session_state.inflammation_history = {
        "time": [sim.time],
        "mean_c": [mean_c],
        "mean_g": [mean_g]
    }


def record_inflammation(sim):
    """Record average mediator concentrations after a simulation step."""

    history = st.session_state.inflammation_history

    history["time"].append(sim.time)
    history["mean_c"].append(float(np.mean(sim.environment[0])))
    history["mean_g"].append(float(np.mean(sim.environment[1])))


# --------------------------------------------------
# PARAMETER LABELS
# --------------------------------------------------

def get_parameter_label(value, baseline):

    if value == baseline:
        return "Baseline"
    elif value < baseline:
        return "power of 0 decrease"
    else:
        return "power of 2 increase"


# --------------------------------------------------
# RENDER CONTROLS
# --------------------------------------------------

def render_controls(create_simulation):
    """Display parameter sliders and simulation controls."""

    st.subheader("Simulation Parameters")

    # ----------------------------------------------
    # CYTOKINE REGIME SELECTOR
    # ----------------------------------------------

    st.subheader("Cytokine Regime")

    regime = st.radio(
        "Select cytokine condition:",
        ["Healthy", "Impaired"],
        horizontal=True,
        key="cytokine_regime"
    )

    # ----------------------------------------------
    # PNR SLIDER
    # ----------------------------------------------

    pnr = st.select_slider(
        "PNR — Neutrophil Recruitment Probability",
        options=PNR_VALUES,
        value=0.02,
        key="pnr",
        format_func=lambda x: f"{x:.2f}",
        help="Controls the probability of recruiting neutrophils."
    )

    pnr_label = get_parameter_label(pnr, 0.02)

    st.metric("Selected PNR", f"{pnr:.2f}")
    st.caption(pnr_label)

    st.divider()

    # ----------------------------------------------
    # PMR SLIDER
    # ----------------------------------------------

    pmr = st.select_slider(
        "PMR — Macrophage Recruitment Probability",
        options=PMR_VALUES,
        value=0.04,
        key="pmr",
        format_func=lambda x: f"{x:.2f}",
        help="Controls the probability of recruiting macrophages."
    )

    pmr_label = get_parameter_label(pmr, 0.04)

    st.metric("Selected PMR", f"{pmr:.2f}")
    st.caption(pmr_label)

    # ----------------------------------------------
    # REINITIALIZE WHEN PARAMETERS CHANGE
    # ----------------------------------------------

    sim = st.session_state.simulation

    if pnr != sim.pnr or pmr != sim.pmr:

        st.session_state.simulation = create_simulation(
            pnr=pnr,
            pmr=pmr
        )

        reset_history(st.session_state.simulation)

        sim = st.session_state.simulation

    st.divider()

    # ----------------------------------------------
    # SIMULATION TIME
    # ----------------------------------------------

    st.subheader("Simulation Progress")

    st.metric(
        "Simulation time",
        f"{sim.time:,} / {MAX_TICKS:,} ticks"
    )

    # ----------------------------------------------
    # START AND RESET BUTTONS
    # ----------------------------------------------

    st.subheader("Simulation Controls")

    # Style Start and Reset buttons
    st.markdown("""
    <style>
    div.stButton > button {
        min-height: 50px;
        font-size: 16px;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        start_clicked = st.button(
        "Start",
        use_container_width=True,
        type="primary",
        disabled=sim.time >= MAX_TICKS
    )

    with col2:
        reset_clicked = st.button(
        "Reset",
        use_container_width=True
    )

    # ----------------------------------------------
    # START SIMULATION
    # ----------------------------------------------

    if start_clicked:

        remaining_ticks = MAX_TICKS - sim.time

        progress_bar = st.progress(0)
        status_text = st.empty()

        for tick in range(remaining_ticks):

            sim.step()
            record_inflammation(sim)

            if (tick + 1) % 100 == 0 or tick + 1 == remaining_ticks:

                progress = (tick + 1) / remaining_ticks

                progress_bar.progress(progress)

                status_text.text(
                    f"Running simulation: {sim.time:,} / "
                    f"{MAX_TICKS:,} ticks"
                )

        status_text.success("Simulation completed!")

    # ----------------------------------------------
    # RESET SIMULATION
    # ----------------------------------------------

    if reset_clicked:

        st.session_state.simulation = create_simulation(
            pnr=pnr,
            pmr=pmr
        )

        reset_history(st.session_state.simulation)

        st.rerun()

    return st.session_state.simulation
