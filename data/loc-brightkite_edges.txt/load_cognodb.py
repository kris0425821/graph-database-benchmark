import os
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USER = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

AUTH = (USER, PASSWORD)

DATASET = "data/loc-brightkite_edges.txt/Brightkite_edges.txt"

BATCH_SIZE = 1000


def load_batch(tx, rows):
    query = """
    UNWIND $rows AS row

    MERGE (source:User {id: row.source})
    MERGE (target:User {id: row.target})

    CREATE (source)-[:CONNECTED_TO]->(target)
    """

    tx.run(query, rows=rows)


def main():

    print("Connecting to CognoDB...")

    with GraphDatabase.driver(URI, auth=AUTH) as driver:

        driver.verify_connectivity()

        print("Connected to CognoDB!")

        df = pd.read_csv(
            DATASET,
            sep=r"\s+",
            comment="#",
            header=None,
            names=["source", "target"]
        )

        print(f"Dataset loaded: {len(df)} relationships")

        with driver.session(database="neo4j") as session:

            total = len(df)

            for start in range(0, total, BATCH_SIZE):

                batch = df.iloc[start:start + BATCH_SIZE]

                rows = batch.to_dict("records")

                session.execute_write(load_batch, rows)

                processed = min(start + BATCH_SIZE, total)

                print(f"Loaded {processed}/{total} relationships")

        print("Data loading complete!")


if __name__ == "__main__":
    main()