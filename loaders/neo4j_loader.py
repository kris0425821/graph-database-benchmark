import os
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = "bolt://127.0.0.1:7687"
USER = "neo4j"
PASSWORD = os.getenv("NEO4J_PASSWORD")

FILE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.txt"
BATCH_SIZE = 5000


def main():
    driver = GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )

    driver.verify_connectivity()
    print("Connected to Neo4j!")

    df = pd.read_csv(
        FILE,
        sep=r"\s+",
        header=None,
        names=["source", "target"]
    )

    total = len(df)
    print(f"Total relationships to load: {total}")

    with driver.session(database="neo4j") as session:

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
                MERGE (a)-[:KNOWS]->(b)
                """,
                records=records
            )

            processed = min(start + BATCH_SIZE, total)
            print(f"Loaded {processed}/{total} relationships")

    driver.close()
    print("Neo4j data loading complete!")


if __name__ == "__main__":
    main()