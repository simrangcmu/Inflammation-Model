
import streamlit as st
import numpy as np


# --------------------------------------------------
# SIMULATION SETTINGS
# --------------------------------------------------

PNR_VALUES = [0.005, 0.01, 0.02]
PMR_VALUES = [0.01, 0.02, 0.04]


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
        return "Below baseline"
    else:
        return "Above baseline"


# --------------------------------------------------
# RENDER CONTROLS
# --------------------------------------------------

def render_controls(create_simulation):
    """Display cytokine regime and recruitment parameter controls."""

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
        format_func=lambda x: f"{x:.3f}",
        help="Controls the probability of recruiting neutrophils."
    )

    pnr_label = get_parameter_label(pnr, 0.02)

    st.metric("Selected PNR", f"{pnr:.3f}")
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

    return st.session_state.simulation
