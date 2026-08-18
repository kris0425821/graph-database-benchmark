import pandas as pd
import redis

FILE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.csv"

HOST = "127.0.0.1"
PORT = 7689

GRAPH_NAME = "brightkite"

BATCH_SIZE = 1000


def main():
    df = pd.read_csv(FILE)

    total = len(df)
    print(f"Total relationships: {total}")

    r = redis.Redis(
        host=HOST,
        port=PORT,
        decode_responses=True,
        socket_timeout=120
    )

    print("Connected to FalkorDB!")

    for start in range(0, total, BATCH_SIZE):

        batch = df.iloc[start:start + BATCH_SIZE]

        edges = [
            [int(row.source), int(row.target)]
            for row in batch.itertuples(index=False)
        ]

        edge_text = ",".join(
            f"[{source},{target}]"
            for source, target in edges
        )

        query = f"""
        UNWIND [{edge_text}] AS edge
        MERGE (a:User {{id: edge[0]}})
        MERGE (b:User {{id: edge[1]}})
        MERGE (a)-[:KNOWS]->(b)
        """

        r.execute_command(
            "GRAPH.QUERY",
            GRAPH_NAME,
            query
        )

        processed = min(start + BATCH_SIZE, total)
        print(f"Processed {processed}/{total}")

    print("FalkorDB loading finished!")


if __name__ == "__main__":
    main()