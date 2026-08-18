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

USER_IDS = [
    0, 1, 2, 3, 4,
    100, 500, 1000, 5000,
    10000, 15000, 20000,
    25000, 30000, 35000,
    40000, 45000
]

RESULT_FILE = "results/lookup_results.csv"


# =========================================================
# Helpers
# =========================================================

def percentile(values, p):

    values = sorted(values)

    index = int(len(values) * p / 100)

    if index >= len(values):
        index = len(values) - 1

    return values[index]


def make_result(database, workload, times):

    return {
        "database": database,
        "workload": workload,
        "iterations": ITERATIONS,
        "p50_ms": percentile(times, 50),
        "p95_ms": percentile(times, 95),
        "avg_ms": statistics.mean(times)
    }


# =========================================================
# Neo4j / CognoDB - Point Lookup
# =========================================================

def run_neo4j(uri, username, password, database, name):

    print(f"\n{name} - point lookup")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    def query(user_id):

        driver.execute_query(
            """
            MATCH (n:User {id: $id})
            RETURN n
            """,
            id=user_id,
            database_=database
        )

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    driver.close()

    return make_result(
        name,
        "point_lookup",
        times
    )


# =========================================================
# FalkorDB - Point Lookup
# =========================================================

def run_falkordb():

    print("\nFalkorDB - point lookup")

    r = redis.Redis(
        host="127.0.0.1",
        port=7689,
        decode_responses=True,
        socket_timeout=60
    )

    def query(user_id):

        r.execute_command(
            "GRAPH.QUERY",
            "brightkite",
            f"""
            MATCH (n:User {{id: {user_id}}})
            RETURN n
            """
        )

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result(
        "FalkorDB",
        "point_lookup",
        times
    )


# =========================================================
# ArangoDB - Point Lookup
# =========================================================

def run_arango():

    print("\nArangoDB - point lookup")

    client = ArangoClient(
        hosts="http://127.0.0.1:8529"
    )

    db = client.db(
        "_system",
        username="root",
        password=os.getenv("ARANGO_PASSWORD")
    )

    def query(user_id):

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

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result(
        "ArangoDB",
        "point_lookup",
        times
    )


# =========================================================
# Neo4j / CognoDB - Indexed / Filtered Lookup
# =========================================================

def run_indexed_lookup_neo4j(
    uri,
    username,
    password,
    database,
    name
):

    print(f"\n{name} - indexed/filtered lookup")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    # Create index if supported
    try:

        with driver.session(database=database) as session:

            session.run(
                "CREATE INDEX user_id_index IF NOT EXISTS "
                "FOR (n:User) ON (n.id)"
            )

    except Exception as e:

        print(f"{name}: index creation skipped: {e}")

    def query(user_id):

        driver.execute_query(
            """
            MATCH (n:User)
            WHERE n.id = $id
            RETURN n
            """,
            id=user_id,
            database_=database
        )

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    driver.close()

    return make_result(
        name,
        "indexed_lookup",
        times
    )


# =========================================================
# FalkorDB - Indexed / Filtered Lookup
# =========================================================

def run_indexed_lookup_falkordb():

    print("\nFalkorDB - indexed/filtered lookup")

    r = redis.Redis(
        host="127.0.0.1",
        port=7689,
        decode_responses=True,
        socket_timeout=60
    )

    def query(user_id):

        r.execute_command(
            "GRAPH.QUERY",
            "brightkite",
            f"""
            MATCH (n:User)
            WHERE n.id = {user_id}
            RETURN n
            """
        )

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result(
        "FalkorDB",
        "indexed_lookup",
        times
    )


# =========================================================
# ArangoDB - Indexed / Filtered Lookup
# =========================================================

def run_indexed_lookup_arango():

    print("\nArangoDB - indexed/filtered lookup")

    client = ArangoClient(
        hosts="http://127.0.0.1:8529"
    )

    db = client.db(
        "_system",
        username="root",
        password=os.getenv("ARANGO_PASSWORD")
    )

    users = db.collection("users")

    # Create persistent index on id
    try:

        indexes = users.indexes()

        has_id_index = any(
            index.get("type") == "persistent"
            and index.get("fields") == ["id"]
            for index in indexes
        )

        if not has_id_index:

            users.add_index(
                {
                    "type": "persistent",
                    "fields": ["id"]
                }
            )

            print("ArangoDB: created index on users.id")

    except Exception as e:

        print(
            f"ArangoDB: index creation skipped: {e}"
        )

    def query(user_id):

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

    for i in range(WARMUP):
        query(USER_IDS[i % len(USER_IDS)])

    times = []

    for i in range(ITERATIONS):

        user_id = USER_IDS[i % len(USER_IDS)]

        start = time.perf_counter()

        query(user_id)

        end = time.perf_counter()

        times.append((end - start) * 1000)

    return make_result(
        "ArangoDB",
        "indexed_lookup",
        times
    )


# =========================================================
# Main
# =========================================================

def main():

    results = []

    # =====================================================
    # POINT LOOKUP
    # =====================================================

    print("\n================================")
    print("POINT LOOKUP")
    print("================================")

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


    # =====================================================
    # INDEXED / FILTERED LOOKUP
    # =====================================================

    print("\n================================")
    print("INDEXED / FILTERED LOOKUP")
    print("================================")

    # -----------------------------------------------------
    # Neo4j
    # -----------------------------------------------------

    results.append(
        run_indexed_lookup_neo4j(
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

    if cognodb_uri and cognodb_password:

        results.append(
            run_indexed_lookup_neo4j(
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
        run_indexed_lookup_falkordb()
    )

    # -----------------------------------------------------
    # ArangoDB
    # -----------------------------------------------------

    results.append(
        run_indexed_lookup_arango()
    )


    # =====================================================
    # SAVE RESULTS
    # =====================================================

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


    # =====================================================
    # PRINT RESULTS
    # =====================================================

    print("\n================================")
    print("LOOKUP BENCHMARK RESULTS")
    print("================================")

    for result in results:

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