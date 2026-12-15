#!/usr/bin/env python3
"""Generate the JSON, AWK, sort, CSV and YAML benchmark files (fixed seeds, so always the same data)."""
import json, os, random
from pathlib import Path

CORPORA = Path(os.environ.get("XTOOLS_BENCH_HOME", Path(__file__).resolve().parents[1])) / "bench/corpora"

# 1. jq corpora: access_23mb.ndjson (150k records, ~22.7 MB) + entries_5k.json + access_115mb.ndjson
jq_dir = CORPORA / "jq"
jq_dir.mkdir(parents=True, exist_ok=True)
ndjson_23 = jq_dir / "access_23mb.ndjson"
if not ndjson_23.exists():
    rng = random.Random(42)
    names = ["alice", "bob", "carol", "dave", "eve", "frank", "grace", "heidi", "ivan", "judy",
             "kate", "liam", "mia", "noah", "olivia", "paul", "quinn", "ruth", "sam", "tara"]
    paths = ["/api/v1/users", "/api/v1/orders", "/api/v1/search", "/api/v2/events",
             "/api/v2/metrics", "/healthz", "/api/v1/auth/login", "/api/v1/items/export"]
    statuses = [200, 200, 200, 200, 201, 204, 304, 400, 401, 403, 404, 500, 502, 503]
    tag_pool = ["prod", "edge", "cache", "auth", "db", "slow", "retry", "v2"]
    tmp = jq_dir / "access_23mb.ndjson.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        for i in range(150_000):
            u = names[i % len(names)]
            uid = 1000 + (i % 5000)
            st = statuses[rng.randrange(len(statuses))]
            p = paths[i % len(paths)]
            ms = round(rng.random() * 450.0, 2)
            t1 = tag_pool[i % len(tag_pool)]
            t2 = tag_pool[(i * 7 + 3) % len(tag_pool)]
            f.write(
                f'{{"id":{i},"ts":1733900000.{i%1000:03d},"user":{{"id":{uid},"name":"{u}_{uid%97}"}},'
                f'"status":{st},"path":"{p}","ms":{ms},"tags":["{t1}","{t2}"]}}\n'
            )
    tmp.rename(ndjson_23)
    print(f"jq access_23mb.ndjson ready ({ndjson_23.stat().st_size / 1e6:.2f} MB)")

entries_5k = jq_dir / "entries_5k.json"
if not entries_5k.exists():
    arr = [{"key": f"k_{i:05d}", "value": i * 3 + 1} for i in range(5000)]
    entries_5k.write_text(json.dumps(arr) + "\n")
    print(f"jq entries_5k.json ready ({entries_5k.stat().st_size / 1e3:.1f} KB)")

ndjson_115 = jq_dir / "access_115mb.ndjson"
if not ndjson_115.exists():
    data = ndjson_23.read_bytes()
    tmp = jq_dir / "access_115mb.ndjson.part"
    with open(tmp, "wb") as f:
        for _ in range(5):
            f.write(data)
    tmp.rename(ndjson_115)
    print(f"jq access_115mb.ndjson ready ({ndjson_115.stat().st_size / 1e6:.2f} MB)")

# 2. awk corpora: log_55mb.txt, data_30mb.csv, data_25mb.tsv
awk_dir = CORPORA / "awk"
awk_dir.mkdir(parents=True, exist_ok=True)
log_55 = awk_dir / "log_55mb.txt"
if not log_55.exists():
    rng = random.Random(101)
    levels = ["INFO", "INFO", "INFO", "INFO", "DEBUG", "WARN", "ERROR"]
    services = ["gateway", "auth", "billing", "search", "worker", "ingest", "cache", "scheduler"]
    methods = ["GET", "POST", "PUT", "DELETE"]
    urls = [
        "http://api.internal/api/v1/users",
        "http://api.internal/api/v1/orders",
        "http://api.internal/static/app.js",
        "http://api.internal/health",
        "http://api.internal/api/v2/query",
    ]
    tmp = awk_dir / "log_55mb.txt.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        # ~55 MB (~650,000 lines)
        for i in range(650_000):
            lv = levels[rng.randrange(len(levels))]
            sv = services[i % len(services)]
            m = methods[i % len(methods)]
            u = urls[i % len(urls)]
            lat = 1 + (i * 37) % 997
            sz = 128 + (i * 113) % 65000
            f.write(f"2026-12-11T{(i%24):02d}:{(i%60):02d}:{(i*7%60):02d}Z {lv} {sv} {m} {u} {lat} {sz} req_{i}\n")
    tmp.rename(log_55)
    print(f"awk log_55mb.txt ready ({log_55.stat().st_size / 1e6:.2f} MB)")

csv_30 = awk_dir / "data_30mb.csv"
if not csv_30.exists():
    cats = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta"]
    regions = ["us-east", "us-west", "eu-west", "eu-central", "ap-south"]
    tmp = awk_dir / "data_30mb.csv.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        for i in range(700_000):
            c = cats[i % len(cats)]
            r = regions[i % len(regions)]
            v1 = (i % 1000) * 1.25 + 0.5
            v2 = (i * 13) % 500
            f.write(f"{i},{c},{v1:.2f},{v2},{r},item_{i%997}\n")
    tmp.rename(csv_30)
    print(f"awk data_30mb.csv ready ({csv_30.stat().st_size / 1e6:.2f} MB)")

tsv_25 = awk_dir / "data_25mb.tsv"
if not tsv_25.exists():
    cats = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]
    regions = ["us-east", "us-west", "eu-west", "ap-south"]
    tmp = awk_dir / "data_25mb.tsv.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        for i in range(600_000):
            f.write(f"row_{i}\t{cats[i%len(cats)]}\t{(i%1000)*0.75:.2f}\t{regions[i%len(regions)]}\t{(i*17)%4096}\n")
    tmp.rename(tsv_25)
    print(f"awk data_25mb.tsv ready ({tsv_25.stat().st_size / 1e6:.2f} MB)")

# 3. sort corpora: sort_words_20mb.txt (mixed case) + sort_presorted_30mb.txt
sort_dir = CORPORA / "sort"
sort_dir.mkdir(parents=True, exist_ok=True)
sort_words = sort_dir / "sort_words_20mb.txt"
if not sort_words.exists():
    rng = random.Random(202)
    prefixes = ["Alpha", "alpha", "BETA", "beta", "Gamma", "gamma", "Delta", "delta",
                "Epsilon", "epsilon", "Zeta", "zeta", "Omega", "omega", "Sigma", "sigma"]
    domains = ["api", "web", "db", "auth", "cache", "queue", "search", "metrics", "edge", "core"]
    tmp = sort_dir / "sort_words_20mb.txt.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        for i in range(600_000):
            p = prefixes[rng.randrange(len(prefixes))]
            d = domains[rng.randrange(len(domains))]
            k = rng.randrange(100_000)
            f.write(f"{p}_{d}_{k:05d}_item_{i%997}\n")
    tmp.rename(sort_words)
    print(f"sort sort_words_20mb.txt ready ({sort_words.stat().st_size / 1e6:.2f} MB)")

sort_pre = sort_dir / "sort_presorted_30mb.txt"
if not sort_pre.exists():
    tmp = sort_dir / "sort_presorted_30mb.txt.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        for i in range(700_000):
            f.write(f"key_{i:07d}_payload_region_{(i//1000)%50:02d}_status_ok\n")
    tmp.rename(sort_pre)
    print(f"sort sort_presorted_30mb.txt ready ({sort_pre.stat().st_size / 1e6:.2f} MB)")

# 4. csv corpora: quoted_35mb.csv (RFC-4180 with quoted commas, escaped "", and embedded newlines)
csv_dir = CORPORA / "csv"
csv_dir.mkdir(parents=True, exist_ok=True)
quoted_csv = csv_dir / "quoted_35mb.csv"
if not quoted_csv.exists():
    rng = random.Random(303)
    cities = ["New York, NY", "San Francisco, CA", "Austin, TX", "Seattle, WA",
              "London, UK", "Berlin, DE", "Tokyo, JP", "Kyiv, UA"]
    notes = [
        'Standard order, no issues',
        'Customer said "urgent" delivery needed',
        'Refund requested, item damaged',
        'Multi-line note:\nSecond line of details',
        'VIP account, "priority, express" handling',
        'Regular shipment',
    ]
    cats = ["electronics", "books", "apparel", "home", "sports", "tools"]
    tmp = csv_dir / "quoted_35mb.csv.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        f.write("id,city,category,amount,qty,notes\n")
        for i in range(380_000):
            city = cities[rng.randrange(len(cities))]
            cat = cats[i % len(cats)]
            amt = round(5.0 + (i * 37 % 99500) / 100.0, 2)
            qty = 1 + (i % 25)
            note = notes[rng.randrange(len(notes))]
            # RFC-4180 escaping
            q_note = '"' + note.replace('"', '""') + '"'
            f.write(f'{i},"{city}",{cat},{amt:.2f},{qty},{q_note}\n')
    tmp.rename(quoted_csv)
    print(f"csv quoted_35mb.csv ready ({quoted_csv.stat().st_size / 1e6:.2f} MB)")

# 5. yq corpora: k8s_20mb.yaml (multi-doc), config_10mb.yaml (nested), cargo_5mb.toml
yq_dir = CORPORA / "yq"
yq_dir.mkdir(parents=True, exist_ok=True)
k8s_yaml = yq_dir / "k8s_20mb.yaml"
if not k8s_yaml.exists():
    kinds = ["Deployment", "Service", "ConfigMap", "Deployment", "Ingress"]
    nss = ["prod", "staging", "payments", "search", "auth", "edge"]
    tmp = yq_dir / "k8s_20mb.yaml.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        # ~20 MB (~40,000 YAML documents)
        for i in range(40_000):
            kind = kinds[i % len(kinds)]
            ns = nss[i % len(nss)]
            rep = 1 + (i % 8)
            port = 8000 + (i % 500)
            if i > 0:
                f.write("---\n")
            f.write(
                f"apiVersion: apps/v1\n"
                f"kind: {kind}\n"
                f"metadata:\n"
                f"  name: svc-{i:05d}\n"
                f"  namespace: {ns}\n"
                f"  labels:\n"
                f"    app: svc-{i%200:03d}\n"
                f"    tier: backend\n"
                f"spec:\n"
                f"  replicas: {rep}\n"
                f"  port: {port}\n"
                f"  enabled: {'true' if i % 3 != 0 else 'false'}\n"
                f"  tags:\n"
                f"    - v{(i%3)+1}\n"
                f"    - {ns}\n"
            )
    tmp.rename(k8s_yaml)
    print(f"yq k8s_20mb.yaml ready ({k8s_yaml.stat().st_size / 1e6:.2f} MB)")

cfg_yaml = yq_dir / "config_10mb.yaml"
if not cfg_yaml.exists():
    tmp = yq_dir / "config_10mb.yaml.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        f.write("version: 2\ncluster: us-east-prod\nservices:\n")
        for i in range(32_000):
            f.write(
                f"  - name: worker-{i:05d}\n"
                f"    host: 10.{(i>>8)&255}.{i&255}.{(i*7)%254+1}\n"
                f"    weight: {10 + (i % 90)}\n"
                f"    healthy: {'true' if i % 5 != 0 else 'false'}\n"
                f"    ports:\n"
                f"      - {8000 + (i % 100)}\n"
                f"      - {9000 + (i % 100)}\n"
            )
    tmp.rename(cfg_yaml)
    print(f"yq config_10mb.yaml ready ({cfg_yaml.stat().st_size / 1e6:.2f} MB)")

cargo_toml = yq_dir / "cargo_5mb.toml"
if not cargo_toml.exists():
    tmp = yq_dir / "cargo_5mb.toml.part"
    with open(tmp, "w", buffering=1 << 20) as f:
        f.write('schema = 1\nworkspace = "bvy-bench"\n\n')
        for i in range(25_000):
            f.write(
                f"[[packages]]\n"
                f'name = "crate-{i:05d}"\n'
                f'version = "0.{i%20}.{i%100}"\n'
                f"edition = 2024\n"
                f'active = {"true" if i % 4 != 0 else "false"}\n'
                f'features = ["simd", "fast-{i%10}"]\n\n'
            )
    tmp.rename(cargo_toml)
    print(f"yq cargo_5mb.toml ready ({cargo_toml.stat().st_size / 1e6:.2f} MB)")

k8s_fast = yq_dir / "k8s_2mb.yaml"
if not k8s_fast.exists():
    docs = k8s_yaml.read_text().split("\n---\n")
    k8s_fast.write_text("\n---\n".join(docs[:4000]) + "\n")

cfg_fast = yq_dir / "config_1mb.yaml"
if not cfg_fast.exists():
    lines = cfg_yaml.read_text().splitlines()
    cfg_fast.write_text("\n".join(lines[:3 + 4000 * 7]) + "\n")

toml_fast = yq_dir / "cargo_200kb.toml"
if not toml_fast.exists():
    tlines = cargo_toml.read_text().splitlines()
    toml_fast.write_text("\n".join(tlines[:3 + 500 * 7]) + "\n")

print("Data files ready.")
