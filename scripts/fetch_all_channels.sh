#!/usr/bin/env bash
# Fetch latest captions from a list of YouTube channels.
# Edit the CHANNELS array to suit your taste.
#
# Usage:
#   ./fetch_all_channels.sh         # default limit 5 per channel
#   ./fetch_all_channels.sh 10      # limit 10 per channel

set -euo pipefail

cd "$(dirname "$0")"

CHANNELS=(
    "@DwarkeshPatel"
    "@AllInPodcast"
    "@latentspace"
    # add your own
)

LIMIT="${1:-5}"

status=0
for ch in "${CHANNELS[@]}"; do
    echo ""
    echo "=== Fetching $ch (limit $LIMIT) ==="
    if ! python3 fetch_youtube_captions.py --channel "$ch" --limit "$LIMIT"; then
        echo "Some videos failed for $ch. See the messages above." >&2
        status=1
    fi
done
exit "$status"
