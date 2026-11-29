import random
import numpy as np
import pandas as pd

from simulation import simulation
from active_neutrophils import Neutrophil
from apoptotic_neutrophils import ApoptoticNeutrophil
from macrophage import Macrophage

'''
RUNS 18 DIFFERENT COMBINATIONS OF PNR AND PMR FOR HEALTHY AND IMPAIRED CHEMOTAXIS SETTINGS OVER 200 TICKS

USES RUN_EXPERIMENTS.PY AND SAVES RESULTS AS TWO CSV FILES
'''
# experiment settings

GRID_SIZE = 100
NUMBER_OF_TICKS = 200

# recruitment probability values
PNR_VALUES = [0.01, 0.02, 0.04]
PMR_VALUES = [0.01, 0.04, 0.16]

# chemotaxis conditions
CHEMOTAXIS_CONDITIONS = {
    "healthy": {
        "k_grad": 80,
        "sigma_mem": 1.0
    },
    "impaired": {
        "k_grad": 8,
        "sigma_mem": 1.2
    }
}


def create_neutrophil_parameters(k_grad, sigma_mem):
    """
    Create the neutrophil parameter dictionary for an experiment.
    """

    return {
        "movesPerTick_n": 2,
        "n_k_grad": k_grad,
        "n_sigma": sigma_mem,
        "prob_neutroReleasePro": 0.5,
        "inc_neutroReleasePro": 0.001
    }


def create_macrophage_parameters(k_grad, sigma_mem):
    """
    Create the macrophage parameter dictionary for an experiment.
    """

    return {
        "movesPerTick_m": 1,
        "prob_macroPhagoApop": 1.0,
        "prob_macroReleaseAnti": 0.8,
        "inc_macroReleaseAnti": 0.001,
        "m_k_grad": k_grad,
        "m_sigma": sigma_mem,
        "prob_macroLeave": 0.8,
        "thresh_macroLeave": 0.02
    }


def collect_simulation_data(current_simulation):
    """
    Collect population and chemical measurements from one simulation.
    """

    # retrieve the agents currently present on the grid
    active_neutrophils = current_simulation.grid.get_agents_by_type(
        Neutrophil
    )

    apoptotic_neutrophils = current_simulation.grid.get_agents_by_type(
        ApoptoticNeutrophil
    )

    macrophages = current_simulation.grid.get_agents_by_type(
        Macrophage
    )

    # count macrophages that have successfully phagocytosed
    activated_macrophages = sum(
        1 for macrophage in macrophages
        if macrophage.activated
    )

    # retrieve the chemical fields
    c = current_simulation.environment[0]
    g = current_simulation.environment[1]

    # return the measurements for this time point
    return {
        "time": current_simulation.time,
        "active_neutrophils": len(active_neutrophils),
        "apoptotic_neutrophils": len(apoptotic_neutrophils),
        "total_macrophages": len(macrophages),
        "activated_macrophages": activated_macrophages,
        "mean_c": np.mean(c),
        "max_c": np.max(c),
        "mean_g": np.mean(g),
        "max_g": np.max(g),
        "total_phagocytosis": sum(
            macrophage.phagocytosis_count
            for macrophage in macrophages
        )
    }


def run_single_experiment(
    chemotaxis_condition,
    pnr,
    pmr,
    number_of_ticks=NUMBER_OF_TICKS,
    random_seed=42
):
    """
    Run one simulation using a specified chemotaxis condition
    and recruitment probability combination.

    Returns:
        time_series: measurements collected throughout the simulation
        summary: final measurements and experiment settings
    """

    # set random seeds to make the experiment reproducible
    random.seed(random_seed)
    np.random.seed(random_seed)

    # retrieve the chemotaxis parameters for this condition
    chemotaxis_parameters = CHEMOTAXIS_CONDITIONS[
        chemotaxis_condition
    ]

    k_grad = chemotaxis_parameters["k_grad"]
    sigma_mem = chemotaxis_parameters["sigma_mem"]

    # create the agent parameter dictionaries
    neutrophil_params = create_neutrophil_parameters(
        k_grad,
        sigma_mem
    )

    macrophage_params = create_macrophage_parameters(
        k_grad,
        sigma_mem
    )

    # initialize a fresh simulation with no initial agents
    current_simulation = simulation(
        grid_size=GRID_SIZE,
        neutrophil_positions=[],
        macrophage_positions=[],
        neutrophil_params=neutrophil_params,
        macrophage_params=macrophage_params,
        pnr=pnr,
        pmr=pmr
    )

    # store measurements throughout the simulation
    measurements = []

    # collect the initial state
    measurements.append(
        collect_simulation_data(current_simulation)
    )

    # advance the simulation one tick at a time
    for tick in range(number_of_ticks):

        current_simulation.step()

        # collect measurements after each tick
        measurements.append(
            collect_simulation_data(current_simulation)
        )

    # convert the measurements into a DataFrame
    time_series = pd.DataFrame(measurements)

    # identify the time of peak active neutrophil population
    peak_neutrophil_index = time_series[
        "active_neutrophils"
    ].idxmax()

    peak_neutrophil_time = int(
        time_series.loc[peak_neutrophil_index, "time"]
    )

    # calculate the final experiment measurements
    summary = {
        "chemotaxis_condition": chemotaxis_condition,
        "k_grad": k_grad,
        "sigma_mem": sigma_mem,
        "pnr": pnr,
        "pmr": pmr,
        "simulation_ticks": number_of_ticks,
        "final_active_neutrophils": int(
            time_series.iloc[-1]["active_neutrophils"]
        ),
        "final_apoptotic_neutrophils": int(
            time_series.iloc[-1]["apoptotic_neutrophils"]
        ),
        "final_macrophages": int(
            time_series.iloc[-1]["total_macrophages"]
        ),
        "final_activated_macrophages": int(
            time_series.iloc[-1]["activated_macrophages"]
        ),
        "final_mean_c": float(time_series.iloc[-1]["mean_c"]),
        "final_max_c": float(time_series.iloc[-1]["max_c"]),
        "final_mean_g": float(time_series.iloc[-1]["mean_g"]),
        "final_max_g": float(time_series.iloc[-1]["max_g"]),
        "peak_active_neutrophils": int(
            time_series["active_neutrophils"].max()
        ),
        "peak_active_neutrophil_time": peak_neutrophil_time
    }

    return time_series, summary