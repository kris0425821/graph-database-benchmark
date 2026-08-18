import pandas as pd
from neo4j import GraphDatabase

URI = "bolt://127.0.0.1:7688"

FILE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.txt"
BATCH_SIZE = 5000


def main():
    # Memgraph does not require authentication in our local setup
    driver = GraphDatabase.driver(URI)

    driver.verify_connectivity()
    print("Connected to Memgraph!")

    # Read the benchmark dataset
    df = pd.read_csv(
        FILE,
        sep=r"\s+",
        header=None,
        names=["source", "target"]
    )

    total = len(df)
    print(f"Total relationships to load: {total}")

    # Load data in batches
    with driver.session() as session:

        for start in range(0, total, BATCH_SIZE):

            batch = df.iloc[start:start + BATCH_SIZE]

            records = [
                {
                    "source": int(row.source),
                    "target": int(row.target)
                }
                for row in batch.itertuples(index=False)
            ]

            session.run(
                """
                UNWIND $records AS row
                MERGE (a:User {id: row.source})
                MERGE (b:User {id: row.target})
                CREATE (a)-[:KNOWS]->(b)
                """,
                records=records
            )

            processed = min(start + BATCH_SIZE, total)
            print(f"Loaded {processed}/{total} relationships")

    driver.close()

    print("Memgraph data loading complete!")


if __name__ == "__main__":
    main()