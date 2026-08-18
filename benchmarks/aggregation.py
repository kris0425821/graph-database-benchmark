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

RESULT_FILE = "results/aggregation_results.csv"


def percentile(values, p):
    values = sorted(values)
    index = int(len(values) * p / 100)

    if index >= len(values):
        index = len(values) - 1

    return values[index]


def make_result(database, times):
    return {
        "database": database,
        "workload": "aggregation",
        "iterations": ITERATIONS,
        "p50_ms": percentile(times, 50),
        "p95_ms": percentile(times, 95),
        "avg_ms": statistics.mean(times)
    }


# =========================================================
# Neo4j / CognoDB
# =========================================================

def run_neo4j(uri, username, password, database, name):

    print(f"\n{name} - aggregation")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    def query():

        driver.execute_query(
            """
            MATCH (n:User)
            RETURN count(n) AS total_users
            """,
            database_=database
        )

    # Warm-up
    for _ in range(WARMUP):
        query()

    times = []

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        query()

        end = time.perf_counter()

        times.append((end - start) * 1000)

    driver.close()

    return make_result(name, times)


# =========================================================
# FalkorDB
# =========================================================

def run_falkordb():

    print("\nFalkorDB - aggregation")

    r = redis.Redis(
        host="127.0.0.1",
        port=7689,
        decode_responses=True,
        socket_timeout=60
    )

    def query():

        r.execute_command(
            "GRAPH.QUERY",
            "brightkite",
            """
            MATCH (n:User)
            RETURN count(n)
            """
        )

    # Warm-up
    for _ in range(WARMUP):
        query()

    times = []

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        query()

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result("FalkorDB", times)


# =========================================================
# ArangoDB
# =========================================================

def run_arango():

    print("\nArangoDB - aggregation")

    client = ArangoClient(
        hosts="http://127.0.0.1:8529"
    )

    db = client.db(
        "_system",
        username="root",
        password=os.getenv("ARANGO_PASSWORD")
    )

    def query():

        cursor = db.aql.execute(
            """
            RETURN LENGTH(
                FOR u IN users
                    RETURN u
            )
            """
        )

        list(cursor)

    # Warm-up
    for _ in range(WARMUP):
        query()

    times = []

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        query()

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result("ArangoDB", times)


# =========================================================
# Main
# =========================================================

def main():

    results = []

    # -----------------------------------------------------
    # Neo4j
    # -----------------------------------------------------

    neo4j_password = os.getenv("NEO4J_PASSWORD")

    results.append(
        run_neo4j(
            "bolt://127.0.0.1:7687",
            "neo4j",
            neo4j_password,
            "neo4j",
            "Neo4j"
        )
    )

    # -----------------------------------------------------
    # CognoDB
    # -----------------------------------------------------

    cognodb_uri = os.getenv("COGNODB_URI")
    cognodb_user = os.getenv("COGNODB_USER")
    cognodb_password = os.getenv("COGNODB_PASSWORD")

    if cognodb_uri and cognodb_password:

        results.append(
            run_neo4j(
                cognodb_uri,
                cognodb_user,
                cognodb_password,
                "neo4j",
                "CognoDB"
            )
        )

    # -----------------------------------------------------
    # FalkorDB
    # -----------------------------------------------------

    results.append(
        run_falkordb()
    )

    # -----------------------------------------------------
    # ArangoDB
    # -----------------------------------------------------

    results.append(
        run_arango()
    )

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
        writer.writerows(results)

    # -----------------------------------------------------
    # Print results
    # -----------------------------------------------------

    print("\n================================")
    print("AGGREGATION BENCHMARK RESULTS")
    print("================================")

    for result in results:

        print(
            f"{result['database']}: "
            f"p50={result['p50_ms']:.3f} ms | "
            f"p95={result['p95_ms']:.3f} ms | "
            f"avg={result['avg_ms']:.3f} ms"
        )

    print(
        f"\nResults saved to {RESULT_FILE}"
    )


if __name__ == "__main__":
    main()