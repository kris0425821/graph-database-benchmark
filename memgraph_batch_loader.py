import pandas as pd
import subprocess
import tempfile
import os

FILE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.csv"
BATCH_SIZE = 5000

df = pd.read_csv(FILE)

total = len(df)
print(f"Total relationships: {total}")

for start in range(0, total, BATCH_SIZE):

    batch = df.iloc[start:start + BATCH_SIZE]

    queries = []

    for row in batch.itertuples(index=False):
        queries.append(
            f"MERGE (a:User {{id: {int(row.source)}}}) "
            f"MERGE (b:User {{id: {int(row.target)}}}) "
            f"CREATE (a)-[:KNOWS]->(b);"
        )

    query_file = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".cypher",
        delete=False,
        encoding="utf-8"
    )

    query_file.write("\n".join(queries))
    query_file.close()

    # Copy query file into the Memgraph container
    subprocess.run(
        [
            "docker", "cp",
            query_file.name,
            "memgraph:/tmp/batch.cypher"
        ],
        check=True
    )

    # Execute through mgconsole interactively using redirected input
    with open(query_file.name, "r", encoding="utf-8") as f:
        result = subprocess.run(
            [
                "docker", "exec", "-i",
                "memgraph",
                "mgconsole",
                "--host", "127.0.0.1",
                "--port", "7687"
            ],
            stdin=f,
            capture_output=True,
            text=True
        )

    os.remove(query_file.name)

    if result.returncode != 0:
        print("ERROR:")
        print(result.stderr)
        break

    processed = min(start + BATCH_SIZE, total)
    print(f"Loaded {processed}/{total}")

print("Memgraph loading finished.")