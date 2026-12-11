#!/bin/sh
# Ship finished clips from the outbox to the server, deleting each one only after it transfers.
set -u

: "${SQUAWK_REMOTE:?Set SQUAWK_REMOTE to user@host:/path/to/inbox/}"
OUTBOX="${OUTBOX:-/outbox}"
INTERVAL="${UPLOAD_INTERVAL:-60}"
KEY="${SSH_KEY:-/keys/id_ed25519}"
KNOWN_HOSTS="${KNOWN_HOSTS:-/keys/known_hosts}"

echo "Uploading $OUTBOX/ to $SQUAWK_REMOTE every ${INTERVAL}s"
while true; do
    # *.tmp files are clips the listener is still writing.
    rsync -a --remove-source-files --exclude='*.tmp' \
        -e "ssh -i $KEY -o UserKnownHostsFile=$KNOWN_HOSTS -o StrictHostKeyChecking=yes -o BatchMode=yes" \
        "$OUTBOX/" "$SQUAWK_REMOTE" \
        || echo "rsync failed (exit $?); retrying in ${INTERVAL}s"
    sleep "$INTERVAL"
done
