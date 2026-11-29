#!/usr/bin/env bash
# Build the AWS Lambda container image, run it locally and send requests to it.
set -euo pipefail
cd "$(dirname "$0")/.."

docker build -t csv-report-function .
container=$(docker run -d --rm -p 127.0.0.1:9000:8080 csv-report-function)
cleanup() {
  status=$?
  if [ "$status" -ne 0 ]; then docker logs "$container"; fi
  docker stop "$container" >/dev/null
}
trap cleanup EXIT

python3 scripts/test_container.py
docker logs "$container" 2>&1 | grep REPORT | tail -2 || true
docker exec "$container" du -sh /var/task
