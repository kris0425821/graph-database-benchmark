#Graph Database Benchmark

1. Overview

This project benchmarks the performance of multiple graph-oriented databases using the Brightkite social-network dataset.

The benchmark compares:

- Neo4j
- CognoDB
- FalkorDB
- ArangoDB
- Memgraph

The goal is to evaluate database performance across different graph workloads using consistent measurements.

The benchmark measures:

- Point lookup
- Indexed / filtered lookup
- 1-hop traversal
- 2-hop traversal
- 3-hop traversal
- Aggregation
- Mixed 80% read / 20% write workload

For each workload, latency is measured using:

- p50 latency
- p95 latency
- Average latency

Each workload uses 10 warm-up operations followed by 100 measured iterations.

---------------------

2. Dataset

The benchmark uses the Brightkite social-network edge dataset.

The dataset contains approximately:

- 295,000 relationships
- 45,609 unique users

The original edge data was converted into CSV format before loading into the databases.

The edge format is:

```text
source,target
---------------
## 3. Databases
Neo4j

Neo4j is a native graph database accessed using the Bolt protocol.

CognoDB

CognoDB was included as one of the graph database systems evaluated in the benchmark.

FalkorDB

FalkorDB was accessed through its Redis-compatible interface.

ArangoDB

ArangoDB was used as a multi-model database with graph traversal capabilities.

Memgraph

Memgraph was successfully loaded with the benchmark dataset and verified using mgconsole.

However, the Python benchmark client encountered an authentication/protocol compatibility issue:

Unsupported authentication token

Because of this issue, Memgraph was excluded from the automated latency measurements rather than reporting incomplete or invalid results.
----------------------
4. Dataset Loading

The Brightkite edge dataset was converted to CSV using Pandas.

Example conversion:

import pandas as pd


SOURCE = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.txt"
OUTPUT = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.csv"


df = pd.read_csv(
    SOURCE,
    sep=r"\s+",
    header=None,
    names=["source", "target"]
)


df.to_csv(
    OUTPUT,
    index=False
)


print(f"Created {len(df)} relationships")

The conversion produced:

295000 relationships

The resulting dataset was loaded into the benchmark databases.
----------------------
5. Benchmark Methodology

Each workload follows the same general methodology.

Warm-up

10 operations are executed before measurements begin.

This reduces the effect of initial connection and startup overhead.

Measurement

100 operations are then measured.

For every operation:

start timer
execute query
stop timer
record latency

Latency is recorded in milliseconds.

Percentiles

The benchmark reports:

p50: median latency
p95: 95th-percentile latency
Average latency

The p50 represents typical performance, while p95 helps identify tail-latency behaviour.
------------------------
6. Workloads
6.1 Point Lookup

A single user is searched by its ID.

Example Neo4j query:

MATCH (n:User {id: $id})
RETURN n
6.2 Indexed / Filtered Lookup

A user is searched using a property filter with an index configured on the user ID where supported.

Example:

MATCH (n:User)
WHERE n.id = $id
RETURN n
6.3 Graph Traversal

Traversal workloads were evaluated at:

1 hop
2 hops
3 hops

Example:

MATCH (start:User {id: $id})
      -[:KNOWS*1]->(target)
RETURN count(target)

The hop count was changed for the 1-hop, 2-hop and 3-hop tests.

6.4 Aggregation

The aggregation workload counts the number of users.

Example:

MATCH (n:User)
RETURN count(n)
6.5 Mixed Read / Write

A mixed workload containing:

80% reads
20% writes

was executed.

The benchmark measured the latency of each operation and calculated p50, p95 and average latency.
-------------------------

7. Point Lookup Results
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	12.216	95.712	22.572
CognoDB	576.725	1235.892	637.614
FalkorDB	4.398	5.773	4.588
ArangoDB	9.505	11.701	9.779
Winner

FalkorDB achieved the lowest p50 latency at approximately 4.398 ms.
---------------------------

8. Indexed / Filtered Lookup Results
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	2.690	38.456	10.384
CognoDB	551.464	1374.746	621.307
FalkorDB	4.397	4.956	4.472
ArangoDB	1.634	4.015	1.948
Winner

ArangoDB achieved the lowest p50 latency at approximately 1.634 ms.

The benchmark also confirmed creation of the persistent users.id index in ArangoDB before measurement.
-----------------

9. Traversal Results
9.1 1-Hop
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	16.608	68.058	28.772
CognoDB	565.304	1296.370	637.651
FalkorDB	4.597	5.859	4.834
ArangoDB	1.894	4.190	2.214

Winner: ArangoDB

9.2 2-Hop
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	15.214	22.008	16.087
CognoDB	565.499	1290.074	636.865
FalkorDB	4.893	18.323	6.623
ArangoDB	4.239	181.113	37.175

Winner by p50: ArangoDB

Although ArangoDB has the lowest p50, its p95 is substantially higher than its p50, indicating increased tail latency.

9.3 3-Hop
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	11.358	143.685	31.866
CognoDB	564.933	1302.803	632.235
FalkorDB	9.289	584.621	111.683
ArangoDB	170.265	15246.582	2277.176

Winner by p50: FalkorDB

The 3-hop workload also demonstrates significant differences in tail latency.

ArangoDB's p95 reached approximately:

15,246.6 ms

compared with a p50 of:

170.3 ms

This indicates a substantial tail-latency increase for deeper traversals.
---------------------

10. Aggregation Results
Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	4.225	11.091	5.142
CognoDB	540.176	974.479	583.647
FalkorDB	0.719	1.018	0.765
ArangoDB	5.199	6.386	5.338
Winner

FalkorDB achieved the lowest aggregation latency.

Its p50 was approximately:

0.719 ms
-------------------

11. Mixed Read / Write Results

The mixed workload used an 80% read / 20% write distribution.

Database	p50 (ms)	p95 (ms)	Average (ms)
Neo4j	2.814	5.134	3.024
CognoDB	539.641	1094.704	590.139
FalkorDB	4.525	9.985	5.505
ArangoDB	1.609	2.924	1.769
Winner

ArangoDB achieved the lowest latency in the mixed workload.
-----------------

12. Overall Results
Workload	Best Database	Best p50
Point lookup	FalkorDB	4.398 ms
Indexed lookup	ArangoDB	1.634 ms
1-hop traversal	ArangoDB	1.894 ms
2-hop traversal	ArangoDB	4.239 ms
3-hop traversal	FalkorDB	9.289 ms
Aggregation	FalkorDB	0.719 ms
Mixed 80/20	ArangoDB	1.609 ms
-------------

13. Throughput

Approximate throughput was calculated from average latency using:

throughput = 1000 / average_latency_ms

This is a latency-derived approximation rather than a separately measured concurrent throughput benchmark.

Selected results:

Database	Workload	Approx. ops/sec
FalkorDB	Point lookup	217.96
ArangoDB	Indexed lookup	513.45
ArangoDB	1-hop	451.59
ArangoDB	2-hop	26.90
FalkorDB	3-hop	8.95
FalkorDB	Aggregation	1307.95
ArangoDB	Mixed 80/20	565.36
---------------------

14. Performance Analysis
FalkorDB

FalkorDB performed particularly well for:

Point lookup
3-hop traversal by p50
Aggregation

Its aggregation workload was the fastest among the tested systems, with a p50 of approximately 0.719 ms.

However, deeper traversal increased tail latency. The 3-hop traversal had a p50 of 9.289 ms but a p95 of approximately 584.621 ms.

ArangoDB

ArangoDB performed particularly well for:

Indexed lookup
1-hop traversal
2-hop traversal by p50
Mixed read/write workload

Its indexed lookup p50 was approximately 1.634 ms.

ArangoDB also achieved the lowest p50 for the mixed workload at approximately 1.609 ms.

However, deeper traversal produced a large increase in tail latency. The 3-hop traversal reached a p95 of approximately 15.25 seconds.

Neo4j

Neo4j provided relatively consistent performance across the workloads.

It was not the fastest database for most workloads in this experiment, but its traversal results remained substantially lower than CognoDB.

For example, its 3-hop traversal had:

p50 = 11.358 ms
p95 = 143.685 ms
CognoDB

CognoDB showed significantly higher latency than the other tested systems across the measured workloads.

Its point lookup p50 was approximately:

576.725 ms

and its aggregation p50 was approximately:

540.176 ms

The benchmark therefore shows a large performance gap between CognoDB and the other tested systems under the selected workload and environment.
--------------

15. Tail Latency

One of the major observations from the benchmark is that p50 and p95 can differ substantially.

For example, ArangoDB's 3-hop traversal produced:

p50 = 170.265 ms
p95 = 15246.582 ms

Similarly, FalkorDB's 3-hop traversal produced:

p50 = 9.289 ms
p95 = 584.621 ms

This demonstrates why reporting only average or median latency can hide occasional expensive queries.

The benchmark therefore reports both p50 and p95.
----------------

16. Limitations

Several limitations should be considered when interpreting the results.

Memgraph

Memgraph was successfully deployed and loaded, but the Python benchmark connection encountered an authentication/protocol compatibility issue.

Therefore, Memgraph results were not included in the latency comparison.

Hardware and Environment

The benchmark was performed on a single local development environment using Docker containers.

Results may differ on:

different CPUs
different memory configurations
different storage devices
different operating systems
production deployments
distributed deployments
Throughput

The reported operations-per-second values are derived from average latency:

1000 / average_latency_ms

They should not be interpreted as independently measured concurrent throughput.

Dataset

The benchmark uses the Brightkite edge dataset and therefore represents the behaviour of these databases for this particular graph structure and workload.
-------------

17. Reproducibility

The project contains scripts for:

loaders/
    arangodb_loader.py
    falkordb_loader.py
    prepare_memgraph.py


benchmarks/
    lookups.py
    traversal.py
    aggregation.py
    mixed_workload.py
    combine_results.py
    analyze_results.py


results/
    lookup_results.csv
    traversal_results.csv
    aggregation_results.csv
    mixed_workload_results.csv
    benchmark_results.csv
    final_analysis.csv

The benchmark scripts use:

10 warm-up operations
100 measured iterations
p50 latency
p95 latency
average latency
18. Conclusion

The benchmark shows that there is no single database that dominates every workload.

FalkorDB performed best for:

Point lookup
3-hop traversal by p50
Aggregation

ArangoDB performed best for:

Indexed lookup
1-hop traversal
2-hop traversal by p50
Mixed read/write workload

Neo4j provided comparatively stable performance but did not achieve the lowest p50 latency in the tested workloads.

CognoDB showed substantially higher latency across the measured workloads in this benchmark environment.

The results also demonstrate that deeper graph traversals can introduce significant tail latency, making p95 an important metric alongside p50.

Overall, the benchmark suggests that database selection should depend on the expected workload rather than assuming that one graph database will always be the fastest.