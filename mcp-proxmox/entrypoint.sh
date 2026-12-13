#!/bin/sh
# Runs as root by default (PUID=0), so every mounted file can be read and changed and new files
# take their folder's owner and permissions (inherit.py). With PUID/PGID set to another user:
# make /data writable for it, then drop to it. Started with `user:` set: run as that user.
set -e
if [ "$(id -u)" = "0" ]; then
    PUID="${PUID:-0}"
    PGID="${PGID:-0}"
    mkdir -p /data
    chown "$PUID:$PGID" /data
    if [ "$PUID" = "0" ] && [ "$PGID" = "0" ]; then
        exec "$@"
    fi
    exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups "$@"
fi
exec "$@"
