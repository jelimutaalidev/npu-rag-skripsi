import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

d = json.load(open('data/results/results_FINAL.json', encoding='utf-8'))

# Top-level keys
print("Top-level keys:", list(d.keys()))

# Overall structure
for key in d:
    val = d[key]
    if isinstance(val, dict):
        print(f"\n{key} keys: {list(val.keys())[:10]}")
    elif isinstance(val, list):
        print(f"\n{key}: list of {len(val)}")
    else:
        print(f"\n{key}: {val}")
