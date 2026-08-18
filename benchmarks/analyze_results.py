import pandas as pd


INPUT = "results/benchmark_results.csv"
OUTPUT = "results/final_analysis.csv"


def main():

    df = pd.read_csv(INPUT)

    print("\n================================")
    print("FINAL BENCHMARK ANALYSIS")
    print("================================")

    # -----------------------------------------------------
    # Calculate approximate sequential throughput
    # -----------------------------------------------------
    # Throughput = operations per second based on average
    # measured latency.
    # -----------------------------------------------------

    df["throughput_ops_sec"] = 1000 / df["avg_ms"]

    # -----------------------------------------------------
    # Find winner for each workload
    # -----------------------------------------------------

    print("\nWORKLOAD WINNERS")
    print("--------------------------------")

    winners = []

    for workload in df["workload"].unique():

        subset = df[df["workload"] == workload]

        winner = subset.loc[
            subset["p50_ms"].idxmin()
        ]

        winners.append({
            "workload": workload,
            "winner": winner["database"],
            "p50_ms": winner["p50_ms"],
            "p95_ms": winner["p95_ms"],
            "avg_ms": winner["avg_ms"],
            "throughput_ops_sec": winner["throughput_ops_sec"]
        })

        print(
            f"{workload}: "
            f"{winner['database']} "
            f"(p50={winner['p50_ms']:.3f} ms)"
        )

    winners_df = pd.DataFrame(winners)

    # -----------------------------------------------------
    # Save complete analysis
    # -----------------------------------------------------

    df.to_csv(
        OUTPUT,
        index=False
    )

    print("\n================================")
    print("THROUGHPUT")
    print("================================")

    for _, row in df.iterrows():

        print(
            f"{row['database']} | "
            f"{row['workload']} | "
            f"{row['throughput_ops_sec']:.2f} ops/sec"
        )

    print("\n================================")
    print("FINAL WINNERS")
    print("================================")

    print(
        winners_df.to_string(index=False)
    )

    print(
        f"\nSaved detailed analysis to: {OUTPUT}"
    )


if __name__ == "__main__":
    main()