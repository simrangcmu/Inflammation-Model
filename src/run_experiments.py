import pandas as pd

from experiments import (
    PNR_VALUES,
    PMR_VALUES,
    CHEMOTAXIS_CONDITIONS,
    NUMBER_OF_TICKS,
    run_single_experiment
)


def main():
    """
    Run all combinations of chemotaxis, PNR, and PMR.

    Save the individual time series and final summaries
    so that the results can be analyzed and visualized later.
    """

    all_summaries = []
    all_time_series = []

    total_experiments = (
        len(CHEMOTAXIS_CONDITIONS)
        * len(PNR_VALUES)
        * len(PMR_VALUES)
    )

    experiment_number = 0

    for chemotaxis_condition in CHEMOTAXIS_CONDITIONS:

        for pnr in PNR_VALUES:

            for pmr in PMR_VALUES:

                experiment_number += 1

                print(
                    f"\nStarting experiment {experiment_number}"
                    f" of {total_experiments}"
                )

                print(
                    f"Chemotaxis: {chemotaxis_condition}, "
                    f"PNR: {pnr}, PMR: {pmr}"
                )

                time_series, summary = run_single_experiment(
                    chemotaxis_condition=chemotaxis_condition,
                    pnr=pnr,
                    pmr=pmr,
                    number_of_ticks=NUMBER_OF_TICKS,
                    random_seed=42
                )

                all_summaries.append(summary)

                time_series["chemotaxis_condition"] = chemotaxis_condition
                time_series["pnr"] = pnr
                time_series["pmr"] = pmr

                all_time_series.append(time_series)

                print("Experiment completed.")
                print(summary)

    summary_dataframe = pd.DataFrame(all_summaries)
    time_series_dataframe = pd.concat(
        all_time_series,
        ignore_index=True
    )

    summary_dataframe.to_csv(
        "../results/experiment_summaries.csv",
        index=False
    )

    time_series_dataframe.to_csv(
        "../results/experiment_time_series.csv",
        index=False
    )

    print("\nAll experiments completed!")
    print("Results saved in the results folder.")


if __name__ == "__main__":
    main()