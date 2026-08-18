SOURCE = "data/loc-brightkite_edges.txt/Brightkite_edges.txt"
OUTPUT = "data/loc-brightkite_edges.txt/Brightkite_edges_benchmark.txt"

LIMIT = 295000

with open(SOURCE, "r") as src, open(OUTPUT, "w") as dst:
    for i, line in enumerate(src):
        if i >= LIMIT:
            break

        dst.write(line)

print(f"Created benchmark dataset with {LIMIT} relationships")