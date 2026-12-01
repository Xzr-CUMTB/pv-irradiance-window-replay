"""Reproduce the physical, ERA5 bridge, and four-site replay experiments."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

import requests

ROOT = Path(__file__).absolute().parent
A = ROOT / "P07/A_radiation"
BSRN = ROOT / "P06/radiation"
OUT = ROOT / "outputs/P07/A"
FROZEN = A / "models"
SITES = A / "online_external_sites.json"


def read_registry(name):
    with (ROOT / "inputs" / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def checksum(data):
    return sha256(data).hexdigest()


def scientific_hash(data, kind):
    if kind != "era5":
        return checksum(data)
    payload = json.loads(data)
    payload.pop("generationtime_ms", None)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return checksum(canonical.encode("utf-8"))


def acquire(row, cache):
    relative = Path(row["path"])
    destination = ROOT / relative
    expected = row["content_sha256"]
    if destination.is_file():
        data = destination.read_bytes()
    elif cache is not None:
        data = (cache / relative).read_bytes()
    else:
        for attempt in range(3):
            try:
                response = requests.get(row["url"], timeout=(15, 90))
                response.raise_for_status()
                data = response.content
                break
            except requests.RequestException as error:
                if attempt == 2 or (error.response is not None and error.response.status_code in (401, 403, 404)):
                    raise
                time.sleep(2 ** attempt)
    if scientific_hash(data, row["typ"]) != expected:
        raise SystemExit(f"Source content differs from the study snapshot: {row['url']}")
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as output:
            output.write(data)
    return dict(row, status="local_cached", http=200, bytes=len(data), sha256=checksum(data))


def write_receipts(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def prepare_data(cache, workers):
    bsrn = read_registry("bsrn_sources.csv")
    archive = read_registry("archive_sources.csv")
    for row in bsrn:
        row.update(path=row["local_path"], typ="bsrn", content_sha256=row["sha256"])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        checked = list(pool.map(lambda row: acquire(row, cache), [*bsrn, *archive]))
    fields = ("month", "doi", "role", "url", "local_path", "support_id", "license",
              "downloaded_bytes", "sha256", "status")
    for token, name in (("XIANGHE", "all"), ("TATENO", "external")):
        series = [dict(r, downloaded_bytes=r["bytes"], status="downloaded_header_verified")
                  for r in checked if r["typ"] == "bsrn" and token in r["support_id"]]
        write_receipts(BSRN / f"radiation_receipts_{name}.csv", series, fields)
    write_receipts(OUT / "acquisition_attempts.csv", [r for r in checked if r["typ"] in {"minute", "era5"}],
                   ("support", "typ", "calendar", "url", "relative", "path", "license",
                    "status", "http", "bytes", "sha256"))
    print(f"Verified {len(checked)} registered input objects.", flush=True)
    run(BSRN / "prepare.py")
    run(A / "prepare_minutes.py")
    run(A / "clock_probe.py")


def run(entry, *args):
    subprocess.run([sys.executable, "-X", "utf8", "-B", str(entry), *map(str, args)],
                   cwd=ROOT, check=True)


def check_models():
    hashes = json.loads((ROOT / "inputs/model_sha256.json").read_text(encoding="utf-8"))
    for path, expected in hashes.items():
        if checksum((ROOT / path).read_bytes()) != expected:
            raise SystemExit(f"Frozen model checksum failed: {path}")


def experiments(retrain, sensitivity):
    check_models()
    run(A / "windows.py")
    run(A / "bridge.py")
    models = OUT / "retrained_models" if retrain else FROZEN
    online_out = OUT / "retrained" if retrain else OUT
    options = ("--train",) if retrain else ()
    run(A / "online.py", "--models", models, "--out", online_out, "--external-sites", SITES, *options)
    run(A / "online_audit.py", "--models", models, "--out", online_out, "--external-sites", SITES)
    if sensitivity:
        for lag in (2, 5):
            run(A / "online.py", "--models", models, "--external-sites", SITES, "--lag", lag,
                "--out", online_out / f"lag_{lag}")
    if not retrain:
        run(ROOT / "check_results.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("data", "experiments", "all"))
    parser.add_argument("--source-cache", type=Path,
                        help="Optional read-only directory with the archive files at the paths in inputs/")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    parser.add_argument("--retrain", action="store_true", help="Fit new models and write a separate set of replay results")
    parser.add_argument("--latency-sensitivity", action="store_true", help="Replay at additional 2- and 5-minute delays")
    args = parser.parse_args()
    if args.stage in {"all", "data"}:
        prepare_data(args.source_cache, args.workers)
    if args.stage in {"all", "experiments"}:
        experiments(args.retrain, args.latency_sensitivity)


if __name__ == "__main__":
    main()
