"""
Author: Simran Gupta
Created by AI (ChatGPT) but reviewed and edited by Simran Gupta
"""
import streamlit as st


PNR_VALUES = [0.005, 0.01, 0.02] #neutrophil recruitment parameters (half each time)
PMR_VALUES = [0.01, 0.02, 0.04] #macrophage recruitment parameters (half each time)


def initialize_simulation(create_simulation):
    """Create the initial simulation."""

    if "simulation" not in st.session_state:
        st.session_state.simulation = create_simulation(
            pnr=0.02, #baseline for neutrophil recruitment
            pmr=0.04  #baseline for macrophage recruitment
        )


#parameters are at baseline if pnr is at 0.02, and pmr is at 0.04 (otherwise below baseline)
def get_parameter_label(value, baseline):

    if value == baseline:
        return "Baseline"
    elif value < baseline:
        return "Below baseline"
    else:
        return "Above baseline"


#we show the controls in the control panel

def render_controls(create_simulation):
    """Display cytokine regime and recruitment parameter controls."""

    st.subheader("Simulation Parameters")

    st.subheader("Cytokine Regime")

    regime = st.radio(
        "Select cytokine condition:",
        ["Healthy", "Impaired"],
        horizontal=True,
        key="cytokine_regime"
    )


    #this is to move the pnr slider between 0.005, 0.01, 0.02

    pnr = st.select_slider(
        "PNR — Neutrophil Recruitment Probability",
        options=PNR_VALUES,
        value=0.02,
        key="pnr",
        format_func=lambda x: f"{x:.3f}", #this rounds to three decimal places
        help="Controls the probability of recruiting neutrophils."
    )

    pnr_label = get_parameter_label(pnr, 0.02)

    st.metric("Selected PNR", f"{pnr:.3f}")
    st.caption(pnr_label)

    st.divider()


    #this creates the pmr slider (move between 0.01, 0.02, 0.04)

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


    #when parameters change, it should reinitialize (reset simulation)

    sim = st.session_state.simulation

    if pnr != sim.pnr or pmr != sim.pmr:

        st.session_state.simulation = create_simulation(
            pnr=pnr,
            pmr=pmr
        )

    return st.session_state.simulation
