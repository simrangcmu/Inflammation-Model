
import streamlit as st
import plotly.graph_objects as go

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from simulation import simulation

from visualizations import (
    render_population_metrics,
    render_spatial_visualization,
    render_inflammation_graph,
    render_inflammation_state,
    render_recruitment_movement_timeline
)

from controls import (
    initialize_simulation,
    render_controls
)

st.set_page_config(
    page_title="Inflammatory Simulation Dashboard",
    page_icon="🧬",
    layout="wide"
)


def create_simulation(pnr=0.02, pmr=0.04):

    # Neutrophil parameters
    neutrophil_params = {
        "movesPerTick_n": 2,
        "n_k_grad": 80,
        "n_sigma": 1.0,
        "prob_neutroReleasePro": 0.5,
        "inc_neutroReleasePro": 0.001
    }

    # Macrophage parameters
    macrophage_params = {
        "movesPerTick_m": 1,
        "prob_macroPhagoApop": 1.0,
        "prob_macroReleaseAnti": 0.8,
        "inc_macroReleaseAnti": 0.001,
        "m_k_grad": 80,
        "m_sigma": 1.0,
        "prob_macroLeave": 0.8,
        "thresh_macroLeave": 0.02
    }

    # Create a new simulation with no initial agents
    sim = simulation(
        grid_size=100,
        neutrophil_positions=[],
        macrophage_positions=[],
        neutrophil_params=neutrophil_params,
        macrophage_params=macrophage_params,
        pnr=pnr,
        pmr=pmr
    )

    return sim


# Initialize the simulation
initialize_simulation(create_simulation)


st.title("Modeling the Inflammatory Response")

background_tab, simulation_tab, discussion_tab = st.tabs(
    [
        "Background & Model",
        "Interactive Simulation",
        "Discussion & Takeaways"
    ]
)

with background_tab:

    st.header("Understanding Inflammation")

    st.markdown("""
    An initial circle of damage can either be an accute injury/wound or a precursor for
    chronic inflammation. The research paper uses COPD, a chronic lung disease, as an example of chronic inflammation.

    Inflammation is used to initiate the body's healing process. Immune cells are recruited to the site of injury,
    remove harmful bacteria, and help resolve the inflammatory response. However, if pro-inflammatory signaling persists 
    or if resolution mechanisms are insufficient, then inflammation can become chronic.
    """)

    st.info(
        "**Our driving question:** How does neutrophil and macrophage recruitment influence pro and anti inflammatory signaling and balance over time?"
    )

    st.divider()

    st.subheader("1. Pro- and anti-inflammatory mediators")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div style="
            background-color:#E8F1FC;
            padding:22px;
            border-radius:12px;
            border-left:5px solid #2563EB;
            min-height:180px;
        ">
            <h3 style="color:#1D4ED8;">
                Pro-inflammatory mediator (c)
            </h3>
            <p style="color:#1F2937; font-size:16px; line-height:1.6;">
                Represents pro-inflammatory signaling that body releases to amplify inflammatory response when 
                injury occurs. 
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="
            background-color:#E8F5EC;
            padding:22px;
            border-radius:12px;
            border-left:5px solid #16A34A;
            min-height:180px;
        ">
            <h3 style="color:#15803D;">
                Anti-inflammatory mediator (g)
            </h3>
            <p style="color:#1F2937; font-size:16px; line-height:1.6;">
                Represents anti-inflammatory signaling that body releases to reduce inflammatory response when
                injury occurs. 
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("2. Recruitment of Neutrophils")

    st.markdown("""
    Neutrophils move towards the site of infection, engulfing bacteria.
    It is recruited by pro-inflammatory mediators and increase inflammation in the area. 
    Their lifespan is relatively short, typically lasting only an hour to a day. 
    """)

    neutrophil_pathway = """
    digraph NeutrophilPathway {
        graph [bgcolor="transparent", rankdir=LR, pad="0.15",
               nodesep="0.25", ranksep="0.35"];

        node [shape=box, style="rounded,filled", fontname="Arial",
              fontsize=11, margin="0.16,0.10", color="#64748b"];

        edge [fontname="Arial", fontsize=9, color="#64748b"];

        Environment [
            label="Local environment\\n(c and g)",
            fillcolor="#E8F1FC"
        ];

        Conditions [
            label="Recruitment conditions met?\\nc > 0.05 and g < 0.015",
            fillcolor="#F1F5F9"
        ];

        PNR [
            label="PNR\\nRecruitment probability",
            fillcolor="#DBEAFE"
        ];

        Neutrophil [
            label="Neutrophil recruited",
            fillcolor="#DCEFE3"
        ];

        Release [
            label="Pro-inflammatory\\nmediator release",
            fillcolor="#FCE8E8"
        ];

        Environment -> Conditions;
        Conditions -> PNR [label="Yes"];
        PNR -> Neutrophil [label="Successful recruitment"];
        Neutrophil -> Release;
        Release -> Environment [label="Changes local c"];
    }
    """

    st.graphviz_chart(
        neutrophil_pathway,
        use_container_width=True
    )


    st.divider()

    st.subheader("3. Recruitment and movement schedule")

    st.markdown("""
    Neutrophils and macrophages are recruited at different times and have different movement schedules. 
    It is important to note that macrophages also have a larger lifespan, typically lasting several days to weeks 
    so don't need to be recruited as frequently as neutrophils. 
    """)

    render_recruitment_movement_timeline()

    st.divider()


    st.subheader("4. Macrophage Clearance vs. Necrosis")

    st.markdown("""
    After neutrophils undergo apoptosis, the macrophages either clear them by engulfing them 
    or fail to clear them, which leads to necrosis. It is important to remove apoptotic neutrophils 
    otherwise, it can cause tissue damage. 
    """)

    outcome_pathway = """
    digraph InflammationOutcomes {

        graph [
            bgcolor="transparent",
            rankdir=LR,
            newrank=true,
            pad="0.15",
            nodesep="0.35",
            ranksep="0.5",
            splines=ortho
        ];

        node [
            shape=box,
            style="rounded,filled",
            fontname="Arial",
            fontsize=10,
            margin="0.12,0.08",
            color="#64748b"
        ];

        edge [
            fontname="Arial",
            fontsize=9,
            color="#64748b"
        ];

        Apoptosis [
            label="Neutrophil\\napoptosis",
            fillcolor="#E8F1FC",
            color="#2563EB"
        ];

        Apoptotic [
            label="Apoptotic\\nneutrophil",
            fillcolor="#F1F5F9"
        ];

        Apoptosis -> Apoptotic;

        Clearance [
            label="Macrophage\\nphagocytosis",
            fillcolor="#E8F5EC",
            color="#16A34A"
        ];

        Activation [
            label="Macrophage\\nactivation",
            fillcolor="#E8F5EC",
            color="#16A34A"
        ];

        Anti [
            label="Anti-inflammatory\\nmediator release (g)",
            fillcolor="#E8F5EC",
            color="#16A34A"
        ];

        Resolution [
            label="Reduced inflammation\\nand tissue damage",
            fillcolor="#DCFCE7",
            color="#16A34A"
        ];

        Necrosis [
            label="Progression toward\\nnecrosis",
            fillcolor="#E8F1FC",
            color="#2563EB"
        ];

        Toxic [
            label="Release of toxic\\ncellular contents",
            fillcolor="#DBEAFE",
            color="#2563EB"
        ];

        Damage [
            label="Additional tissue damage\\nand inflammation",
            fillcolor="#BFDBFE",
            color="#2563EB"
        ];

        Apoptotic -> Clearance;
        Clearance -> Activation -> Anti -> Resolution;

        Apoptotic -> Necrosis;
        Necrosis -> Toxic -> Damage;

        { rank=same; Clearance; Necrosis; }
        { rank=same; Activation; Toxic; }
        { rank=same; Anti; Damage; }
        { rank=same; Resolution; }
    }
    """

    st.graphviz_chart(
        outcome_pathway,
        use_container_width=True,
        height=350
    )

    st.markdown("""
    <div style="
        display:flex;
        gap:14px;
        flex-wrap:wrap;
        margin-top:12px;
    ">
        <div style="
            flex:1;
            min-width:220px;
            background:#E8F5EC;
            border-left:5px solid #16A34A;
            border-radius:10px;
            padding:16px;
        ">
            <h4 style="color:#15803D;">Resolution</h4>
            <p style="color:#1F2937;">
                Macrophages engulf apoptotic neutrophils, and release 
                anti-inflammatory mediator (g), which regulates the inflammatory response.
            </p>
        </div>
        <div style="
            flex:1;
            min-width:220px;
            background:#E8F1FC;
            border-left:5px solid #2563EB;
            border-radius:10px;
            padding:16px;
        ">
            <h4 style="color:#1D4ED8;">Necrosis</h4>
            <p style="color:#1F2937;">
                When apoptotic neutrophils are not cleared, they undergo necrosis 
                which contributes to additional tissue damage. 
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.subheader("5. Cytokine Concentrations")

    st.markdown("""
    Cytokines are signaling molecules that regulate the inflammatory response. 
    While we have pro-inflammatory mediator and anti-inflammatory mediator concentrations, 
    cytokines are what coordinate the inflammatory response. 

    Healthy Regime: Cytokine signaling can help support a resolved inflammatory response by allowing 
    neutrophils and macrophages to coordinate their actions effectively.

    Impaired Regime: Cytokine singaling disrupts recruitment, which can lead to lack of neutrophil and macrophage clearance
    and thus chronic inflammation. 
    """)

    st.divider()

    # --------------------------------------------------
    # 6. FOLLOWING INFLAMMATION OVER TIME
    # --------------------------------------------------

    st.subheader("6. Following inflammation over time")

    st.markdown("""
    In the interactive simulation tab, we have created a time-series graph that tracks the 
    pro-inflammatory mediator (c) and anti-inflammatory mediator (g) concentrations over time. 
    At the end of the simulation (12,000 ticks), the graph will show that inflammation is either resolved or chronic. 
    """)

    state_col1, state_col2, state_col3 = st.columns(3)

    with state_col1:
        st.markdown("""
        <div style="border-top:5px solid #22C55E; padding:12px;">
            <h4>Stable / Resolved</h4>
            <p>Inflammatory signaling remains relatively low or settles
            toward a stable level.</p>
        </div>
        """, unsafe_allow_html=True)

    with state_col2:
        st.markdown("""
        <div style="border-top:5px solid #EF4444; padding:12px;">
            <h4>Chronic</h4>
            <p>Pro-inflammatory signaling remains elevated, suggesting
            that inflammation is not resolving.</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()


# ==================================================
# TAB 2: INTERACTIVE SIMULATION
# ==================================================

with simulation_tab:

    st.header("Interactive Simulation")

    control_column, visualization_column = st.columns([1, 4])

    with control_column:

        sim = render_controls(create_simulation)

        st.metric("Simulation time", f"{sim.time} ticks")

    with visualization_column:

        # Population metrics
        render_population_metrics(sim)

        st.divider()

        # Spatial map and time-series graph
        spatial_column, graph_column = st.columns(2)

        with spatial_column:

            render_spatial_visualization(sim)

        with graph_column:

            render_inflammation_state(
                st.session_state.inflammation_history
            )

            render_inflammation_graph(
                st.session_state.inflammation_history
            )


# ==================================================
# TAB 3: DISCUSSION & TAKEAWAYS
# ==================================================

with discussion_tab:

    st.header("Discussion & Takeaways")

    st.markdown("""
    The goal of this project was to model the inflammatory response 
    by looking into the balance between pro-inflammatory and anti-inflammatory 
    mediators and cytokines that coordinate the inflammatory response. 
    We can see how different combinations of neutrophil, macrophage recruitment 
    and cytokine state and impact whether inflammation resolves or becomes chronic. 
    """)

    st.divider()

    # --------------------------------------------------
    # 1. EXPERIMENTAL COMPARISONS
    # --------------------------------------------------

    st.subheader("1. Experimental Comparisons")

    st.markdown("""
    The simulation allowed us to work with different combinations of 
    neutrophil recruitment and macrophage recruitment and its combined 
    recruitment effects. 
    """)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div style="
            background:#E8F1FC;
            border-left:5px solid #2563EB;
            border-radius:12px;
            padding:20px;
            min-height:230px;
        ">
            <h3 style="color:#1D4ED8;">01. Neutrophil Recruitment</h3>
            <p style="color:#1F2937;">
                <b>Variable: PNR</b>
            </p>
            <p style="color:#1F2937; line-height:1.6;">
                Changes in neutrophil recruitment affect pro-inflammatory 
                mediator levels and the overall inflammatory response.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="
            background:#E8F5EC;
            border-left:5px solid #16A34A;
            border-radius:12px;
            padding:20px;
            min-height:230px;
        ">
            <h3 style="color:#15803D;">02. Macrophage Recruitment</h3>
            <p style="color:#1F2937;">
                <b>Variable: PMR</b>
            </p>
            <p style="color:#1F2937; line-height:1.6;">
                Changes in macrophage recruitment affects apoptotic neutrophil
                clearance and anti-inflammatory signaling.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    st.markdown("""
    <div style="
        background:#F0F5FA;
        border-left:5px solid #64748B;
        border-radius:12px;
        padding:20px;
    ">
        <h3 style="color:#334155;">03. Combined Recruitment Effects</h3>
        <p style="color:#1F2937;">
            <b>Variables: PNR and PMR</b>
        </p>
        <p style="color:#1F2937; line-height:1.6;">
            We looked into how various combinations of neutrophil and macrophage 
            recruitment along with whether the cytokine signaling is healthy regime or 
            impaired regime affect the inflammatory response. Together, we worked with 18 
            unique combinations of these variables.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # --------------------------------------------------
    # 2. INFLAMMATORY RESPONSE PATTERNS
    # --------------------------------------------------

    st.subheader("2. Inflammatory Response Patterns")

    st.markdown("""
    Changes in mediator concentrations over time can be used to
    investigate three possible patterns of inflammatory behavior.
    """)

    state1, state2 = st.columns(2)

    with state1:
        st.markdown("""
        <div style="
            background:#E8F5EC;
            border-top:5px solid #16A34A;
            border-radius:12px;
            padding:18px;
            min-height:210px;
        ">
            <h3 style="color:#15803D;">Stable / Resolved</h3>
            <p style="color:#1F2937; line-height:1.6;">
                Inflammatory activity remains low or decreases over
                time, suggesting that it is resolved. 
            </p>
        </div>
        """, unsafe_allow_html=True)

    with state2:
        st.markdown("""
        <div style="
            background:#F0F5FA;
            border-top:5px solid #475569;
            border-radius:12px;
            padding:18px;
            min-height:210px;
        ">
            <h3 style="color:#334155;">Chronic</h3>
            <p style="color:#1F2937; line-height:1.6;">
                Inflammatory activity remains elevated over time,
                suggesting that it is chronic (not resolving). 
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()


    # --------------------------------------------------
    # 3. LIMITATIONS AND FUTURE DIRECTIONS
    # --------------------------------------------------

    st.subheader("3. Limitations & Future Directions")

    limitation_col, future_col = st.columns(2)

    with limitation_col:
        st.markdown("""
        <div style="
            background:#F1F5F9;
            border-radius:12px;
            padding:20px;
            min-height:230px;
        ">
            <h3 style="color:#334155;">Limitations</h3>
            <ul style="color:#1F2937; line-height:1.8;">
                <li>Differences between the model and real biological systems</li>
                <li>Macrophages don't die in the paper</li>
                <li>Neutrophils only release pro-inflammatory mediators and macrophage only release anti-inflammatory mediators</li>
                <li>Model behavior depends on selected parameters</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with future_col:
        st.markdown("""
        <div style="
            background:#E8F5EC;
            border-radius:12px;
            padding:20px;
            min-height:230px;
        ">
            <h3 style="color:#15803D;">Future Directions</h3>
            <ul style="color:#1F2937; line-height:1.8;">
                <li>Relate model predictions to experimental data</li>
                <li>Compare repeated simulation runs</li>
                <li>Compare more parameter values</li>
                <li>Investigate consistency across recruitment conditions</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
