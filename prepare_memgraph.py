import pandas as pd

SOURCE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.txt"
OUTPUT = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.csv"

df = pd.read_csv(
    SOURCE,
    sep=r"\s+",
    header=None,
    names=["source", "target"]
)

df.to_csv(OUTPUT, index=False)

print(f"Created {len(df)} relationships")