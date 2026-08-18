import os
import pandas as pd
from arango import ArangoClient
from dotenv import load_dotenv

load_dotenv()

FILE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.csv"

HOST = "http://127.0.0.1:8529"

USERNAME = "root"
PASSWORD = os.getenv("ARANGO_PASSWORD")

DATABASE = "_system"

USER_COLLECTION = "users"
EDGE_COLLECTION = "knows"

BATCH_SIZE = 5000


def main():

    print("Connecting to ArangoDB...")

    client = ArangoClient(hosts=HOST)

    db = client.db(
        DATABASE,
        username=USERNAME,
        password=PASSWORD
    )

    print("Connected to ArangoDB!")

    # Create document collection if it doesn't exist
    if not db.has_collection(USER_COLLECTION):
        db.create_collection(USER_COLLECTION)

    # Create edge collection if it doesn't exist
    if not db.has_collection(EDGE_COLLECTION):
        db.create_collection(
            EDGE_COLLECTION,
            edge=True
        )

    users = db.collection(USER_COLLECTION)
    edges = db.collection(EDGE_COLLECTION)

    # Read benchmark dataset
    df = pd.read_csv(FILE)

    total = len(df)

    print(f"Total relationships: {total}")

    # --------------------------------------------------
    # Create unique user nodes
    # --------------------------------------------------

    unique_nodes = pd.unique(
        df[["source", "target"]].values.ravel()
    )

    print(f"Unique nodes: {len(unique_nodes)}")

    user_documents = [
        {
            "_key": str(int(node)),
            "id": int(node)
        }
        for node in unique_nodes
    ]

    for start in range(0, len(user_documents), BATCH_SIZE):

        batch = user_documents[start:start + BATCH_SIZE]

        users.insert_many(
            batch,
            overwrite=False,
            silent=True
        )

        processed = min(
            start + BATCH_SIZE,
            len(user_documents)
        )

        print(
            f"Created users: "
            f"{processed}/{len(user_documents)}"
        )

    # --------------------------------------------------
    # Create relationships
    # --------------------------------------------------

    edge_documents = []

    for row in df.itertuples(index=False):

        source = str(int(row.source))
        target = str(int(row.target))

        edge_documents.append(
            {
                "_from": f"{USER_COLLECTION}/{source}",
                "_to": f"{USER_COLLECTION}/{target}",
                "source": int(row.source),
                "target": int(row.target)
            }
        )

        if len(edge_documents) >= BATCH_SIZE:

            edges.insert_many(
                edge_documents,
                overwrite=False,
                silent=True
            )

            edge_documents.clear()

    # Insert remaining edges
    if edge_documents:
        edges.insert_many(
            edge_documents,
            overwrite=False,
            silent=True
        )

    print("ArangoDB loading complete!")

    print(f"Users: {users.count()}")
    print(f"Relationships: {edges.count()}")


if __name__ == "__main__":
    main()