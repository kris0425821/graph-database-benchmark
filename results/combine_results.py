import pandas as pd
import os


FILES = [
    "results/lookup_results.csv",
    "results/traversal_results.csv",
    "results/aggregation_results.csv",
    "results/mixed_workload_results.csv"
]

OUTPUT = "results/benchmark_results.csv"


def main():

    dataframes = []

    for file in FILES:

        if os.path.exists(file):

            df = pd.read_csv(file)

            if not df.empty:
                dataframes.append(df)

                print(
                    f"Loaded {file}: "
                    f"{len(df)} rows"
                )

        else:

            print(f"WARNING: {file} not found")

    if not dataframes:

        print("No benchmark results found.")
        return

    combined = pd.concat(
        dataframes,
        ignore_index=True
    )

    combined.to_csv(
        OUTPUT,
        index=False
    )

    print("\n================================")
    print("COMBINED BENCHMARK RESULTS")
    print("================================")

    print(combined.to_string(index=False))

    print(
        f"\nSaved combined results to: {OUTPUT}"
    )


if __name__ == "__main__":
    main()