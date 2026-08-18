import os
import time
import statistics
import csv
import random

import redis
from neo4j import GraphDatabase
from arango import ArangoClient
from dotenv import load_dotenv


load_dotenv()

ITERATIONS = 100
WARMUP = 10

READ_RATIO = 0.8
WRITE_RATIO = 0.2

USER_IDS = [
    0, 1, 2, 3, 4,
    100, 500, 1000, 5000,
    10000, 15000, 20000,
    25000, 30000, 35000,
    40000, 45000
]

RESULT_FILE = "results/mixed_workload_results.csv"


# =========================================================
# Helpers
# =========================================================

def percentile(values, p):

    values = sorted(values)

    index = int(len(values) * p / 100)

    if index >= len(values):
        index = len(values) - 1

    return values[index]


def make_result(database, times):

    return {
        "database": database,
        "workload": "mixed_80_read_20_write",
        "iterations": ITERATIONS,
        "p50_ms": percentile(times, 50),
        "p95_ms": percentile(times, 95),
        "avg_ms": statistics.mean(times)
    }


def is_read(operation_number):

    return operation_number % 5 != 0


# =========================================================
# Neo4j / CognoDB
# =========================================================

def run_neo4j(uri, username, password, database, name):

    print(f"\n{name} - mixed workload")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    def read_query(user_id):

        driver.execute_query(
            """
            MATCH (n:User {id: $id})
            RETURN n
            """,
            id=user_id,
            database_=database
        )

    def write_query(user_id, target_id):

        driver.execute_query(
            """
            MATCH (a:User {id: $source_id})
            MATCH (b:User {id: $target_id})
            MERGE (a)-[:BENCHMARK_REL]->(b)
            """,
            source_id=user_id,
            target_id=target_id,
            database_=database
        )

    # -----------------------------------------------------
    # Warm-up
    # -----------------------------------------------------

    for i in range(WARMUP):

        user_id = USER_IDS[i % len(USER_IDS)]

        read_query(user_id)

    # -----------------------------------------------------
    # Measured workload
    # -----------------------------------------------------

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        if is_read(i):

            read_query(user_id)

        else:

            target_id = USER_IDS[
                (i + 1) % len(USER_IDS)
            ]

            write_query(
                user_id,
                target_id
            )

        end = time.perf_counter()

        times.append(
            (end - start) * 1000
        )

    driver.close()

    return make_result(
        name,
        times
    )


# =========================================================
# FalkorDB
# =========================================================

def run_falkordb():

    print("\nFalkorDB - mixed workload")

    r = redis.Redis(
        host="127.0.0.1",
        port=7689,
        decode_responses=True,
        socket_timeout=60
    )

    def read_query(user_id):

        r.execute_command(
            "GRAPH.QUERY",
            "brightkite",
            f"""
            MATCH (n:User {{id: {user_id}}})
            RETURN n
            """
        )

    def write_query(user_id, target_id):

        r.execute_command(
            "GRAPH.QUERY",
            "brightkite",
            f"""
            MATCH (a:User {{id: {user_id}}})
            MATCH (b:User {{id: {target_id}}})
            MERGE (a)-[:BENCHMARK_REL]->(b)
            """
        )

    # Warm-up

    for i in range(WARMUP):

        user_id = USER_IDS[
            i % len(USER_IDS)
        ]

        read_query(user_id)

    # Measured workload

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[
            i % len(USER_IDS)
        ]

        start = time.perf_counter()

        if is_read(i):

            read_query(user_id)

        else:

            target_id = USER_IDS[
                (i + 1) % len(USER_IDS)
            ]

            write_query(
                user_id,
                target_id
            )

        end = time.perf_counter()

        times.append(
            (end - start) * 1000
        )

    return make_result(
        "FalkorDB",
        times
    )


# =========================================================
# ArangoDB
# =========================================================

def run_arango():

    print("\nArangoDB - mixed workload")

    client = ArangoClient(
        hosts="http://127.0.0.1:8529"
    )

    db = client.db(
        "_system",
        username="root",
        password=os.getenv("ARANGO_PASSWORD")
    )

    users = db.collection("users")

    if not db.has_collection("relationships"):
        db.create_collection("relationships")

    relationships = db.collection("relationships")

    def read_query(user_id):

        cursor = db.aql.execute(
            """
            FOR u IN users
                FILTER u.id == @id
                RETURN u
            """,
            bind_vars={
                "id": user_id
            }
        )

        list(cursor)

    def write_query(user_id, target_id):

        relationships.insert(
            {
                "_from": f"users/{user_id}",
                "_to": f"users/{target_id}",
                "type": "BENCHMARK_REL"
            },
            overwrite=False
        )

    # Warm-up

    for i in range(WARMUP):

        user_id = USER_IDS[
            i % len(USER_IDS)
        ]

        read_query(user_id)

    # Measured workload

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[
            i % len(USER_IDS)
        ]

        start = time.perf_counter()

        if is_read(i):

            read_query(user_id)

        else:

            target_id = USER_IDS[
                (i + 1) % len(USER_IDS)
            ]

            write_query(
                user_id,
                target_id
            )

        end = time.perf_counter()

        times.append(
            (end - start) * 1000
        )

    return make_result(
        "ArangoDB",
        times
    )


# =========================================================
# Main
# =========================================================

def main():

    results = []

    print("\n================================")
    print("MIXED READ / WRITE BENCHMARK")
    print("================================")

    print(
        f"Workload: {int(READ_RATIO * 100)}% reads / "
        f"{int(WRITE_RATIO * 100)}% writes"
    )

    # -----------------------------------------------------
    # Neo4j
    # -----------------------------------------------------

    neo4j_password = os.getenv(
        "NEO4J_PASSWORD"
    )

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

    cognodb_uri = os.getenv(
        "COGNODB_URI"
    )

    cognodb_user = os.getenv(
        "COGNODB_USER"
    )

    cognodb_password = os.getenv(
        "COGNODB_PASSWORD"
    )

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

        writer.writerows(
            results
        )

    # -----------------------------------------------------
    # Print results
    # -----------------------------------------------------

    print("\n================================")
    print("MIXED WORKLOAD RESULTS")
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