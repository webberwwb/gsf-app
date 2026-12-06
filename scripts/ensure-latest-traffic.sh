#!/bin/bash
# Route a deployed service to LATEST and fail if it is not actually serving it.
set -euo pipefail

SERVICE=${1:?Usage: ensure-latest-traffic.sh SERVICE REGION PROJECT}
REGION=${2:?Region is required}
PROJECT=${3:?Project is required}

gcloud run services update-traffic "$SERVICE" \
    --to-latest --region "$REGION" --project "$PROJECT"

gcloud run services describe "$SERVICE" \
    --region "$REGION" --project "$PROJECT" --format=json |
    python3 -c '
import json
import sys

service = json.load(sys.stdin)
status = service.get("status", {})
configured = [t for t in service.get("spec", {}).get("traffic", []) if t.get("percent", 0) > 0]
serving = [t for t in status.get("traffic", []) if t.get("percent", 0) > 0]
latest = status.get("latestReadyRevisionName")
ready = any(c.get("type") == "Ready" and c.get("status") == "True" for c in status.get("conditions", []))
follows_latest = (
    len(configured) == 1
    and configured[0].get("latestRevision") is True
    and configured[0].get("percent") == 100
)
serves_latest = (
    latest
    and latest == status.get("latestCreatedRevisionName")
    and len(serving) == 1
    and serving[0].get("revisionName") == latest
    and serving[0].get("percent") == 100
)
if not (ready and follows_latest and serves_latest):
    print("ERROR: deployment is not serving 100% LATEST; check Cloud Run traffic and revision readiness.", file=sys.stderr)
    sys.exit(1)
print("Verified 100% LATEST: " + latest)
'
