import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USER = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

AUTH = (USER, PASSWORD)

with GraphDatabase.driver(URI, auth=AUTH) as driver:
    driver.verify_connectivity()
    print("Connected to CognoDB!")

    # Count nodes
    records, summary, keys = driver.execute_query(
        "MATCH (n) RETURN count(n) AS node_count",
        database_="neo4j"
    )

    print(f"Total nodes: {records[0]['node_count']}")

    # Count relationships
    records, summary, keys = driver.execute_query(
        "MATCH ()-[r]->() RETURN count(r) AS relationship_count",
        database_="neo4j"
    )

    print(f"Total relationships: {records[0]['relationship_count']}")