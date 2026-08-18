import os
import time
import statistics
import csv

import redis
from neo4j import GraphDatabase
from arango import ArangoClient
from dotenv import load_dotenv


load_dotenv()

ITERATIONS = 100
WARMUP = 10

# Start nodes used for the traversal benchmark.
USER_IDS = [
    0, 1, 2, 3, 4,
    100, 500, 1000, 5000,
    10000, 15000, 20000,
    25000, 30000, 35000,
    40000, 45000
]

RESULT_FILE = "results/traversal_results.csv"


def percentile(values, p):

    values = sorted(values)

    index = int(len(values) * p / 100)

    if index >= len(values):
        index = len(values) - 1

    return values[index]


def make_result(database, hop, times):

    return {
        "database": database,
        "workload": f"{hop}_hop",
        "iterations": ITERATIONS,
        "p50_ms": percentile(times, 50),
        "p95_ms": percentile(times, 95),
        "avg_ms": statistics.mean(times)
    }


# =========================================================
# Neo4j / CognoDB
# =========================================================

def run_neo4j(uri, username, password, database, name):

    print(f"\n{name} - traversal")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    results = []

    for hop in [1, 2, 3]:

        print(f"{name} - {hop}-hop")

        def query(user_id):

            driver.execute_query(
                f"""
                MATCH (start:User {{id: $id}})
                      -[:KNOWS*{hop}]->(target)
                RETURN count(target) AS count
                """,
                id=user_id,
                database_=database
            )

        # Warm-up
        for i in range(WARMUP):
            query(USER_IDS[i % len(USER_IDS)])

        times = []

        for i in range(ITERATIONS):

            user_id = USER_IDS[i % len(USER_IDS)]

            start = time.perf_counter()

            query(user_id)

            end = time.perf_counter()

            times.append((end - start) * 1000)

        results.append(
            make_result(
                name,
                hop,
                times
            )
        )

    driver.close()

    return results


# =========================================================
# FalkorDB
# =========================================================

def run_falkordb():

    print("\nFalkorDB - traversal")

    r = redis.Redis(
        host="127.0.0.1",
        port=7689,
        decode_responses=True,
        socket_timeout=60
    )

    results = []

    for hop in [1, 2, 3]:

        print(f"FalkorDB - {hop}-hop")

        def query(user_id):

            r.execute_command(
                "GRAPH.QUERY",
                "brightkite",
                f"""
                MATCH (start:User {{id: {user_id}}})
                      -[:KNOWS*{hop}]->(target)
                RETURN count(target)
                """
            )

        # Warm-up
        for i in range(WARMUP):
            query(USER_IDS[i % len(USER_IDS)])

        times = []

        for i in range(ITERATIONS):

            user_id = USER_IDS[i % len(USER_IDS)]

            start = time.perf_counter()

            query(user_id)

            end = time.perf_counter()

            times.append((end - start) * 1000)

        results.append(
            make_result(
                "FalkorDB",
                hop,
                times
            )
        )

    return results


# =========================================================
# ArangoDB
# =========================================================

def run_arango():

    print("\nArangoDB - traversal")

    client = ArangoClient(
        hosts="http://127.0.0.1:8529"
    )

    db = client.db(
        "_system",
        username="root",
        password=os.getenv("ARANGO_PASSWORD")
    )

    results = []

    for hop in [1, 2, 3]:

        print(f"ArangoDB - {hop}-hop")

        def query(user_id):

            cursor = db.aql.execute(
                f"""
                FOR v, e, p IN 1..{hop}
                    OUTBOUND CONCAT("users/", @id)
                    knows
                    RETURN v
                """,
                bind_vars={
                    "id": user_id
                }
            )

            list(cursor)

        # Warm-up
        for i in range(WARMUP):
            query(USER_IDS[i % len(USER_IDS)])

        times = []

        for i in range(ITERATIONS):

            user_id = USER_IDS[i % len(USER_IDS)]

            start = time.perf_counter()

            query(user_id)

            end = time.perf_counter()

            times.append((end - start) * 1000)

        results.append(
            make_result(
                "ArangoDB",
                hop,
                times
            )
        )

    return results


# =========================================================
# Main
# =========================================================

def main():

    all_results = []

    # -----------------------------------------------------
    # Neo4j
    # -----------------------------------------------------

    neo4j_password = os.getenv("NEO4J_PASSWORD")

    neo4j_results = run_neo4j(
        "bolt://127.0.0.1:7687",
        "neo4j",
        neo4j_password,
        "neo4j",
        "Neo4j"
    )

    all_results.extend(neo4j_results)

    # -----------------------------------------------------
    # CognoDB
    # -----------------------------------------------------

    cognodb_uri = os.getenv("COGNODB_URI")
    cognodb_user = os.getenv("COGNODB_USER")
    cognodb_password = os.getenv("COGNODB_PASSWORD")

    if cognodb_uri and cognodb_password:

        cognodb_results = run_neo4j(
            cognodb_uri,
            cognodb_user,
            cognodb_password,
            "neo4j",
            "CognoDB"
        )

        all_results.extend(cognodb_results)

    # -----------------------------------------------------
    # FalkorDB
    # -----------------------------------------------------

    falkordb_results = run_falkordb()

    all_results.extend(falkordb_results)

    # -----------------------------------------------------
    # ArangoDB
    # -----------------------------------------------------

    arango_results = run_arango()

    all_results.extend(arango_results)

    # -----------------------------------------------------
    # Save results
    # -----------------------------------------------------

    os.makedirs(
        "results",
        exist_ok=True
    )

    with open(
        RESULT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "database",
                "workload",
                "iterations",
                "p50_ms",
                "p95_ms",
                "avg_ms"
            ]
        )

        writer.writeheader()

        writer.writerows(
            all_results
        )

    # -----------------------------------------------------
    # Print results
    # -----------------------------------------------------

    print("\n================================")
    print("TRAVERSAL BENCHMARK RESULTS")
    print("================================")

    for result in all_results:

        print(
            f"{result['database']} "
            f"{result['workload']}: "
            f"p50={result['p50_ms']:.3f} ms | "
            f"p95={result['p95_ms']:.3f} ms | "
            f"avg={result['avg_ms']:.3f} ms"
        )

    print(
        f"\nResults saved to {RESULT_FILE}"
    )


if __name__ == "__main__":
    main()