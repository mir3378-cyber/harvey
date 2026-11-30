#!/bin/sh
# `harvey <command>` inside the Railway container. Always runs as the harvey user, so files Harvey writes
# (the database, tokens, config) stay owned by it even when you run commands from `railway ssh` as root.
cd /app || exit 1
if [ "$(id -u)" = "0" ]; then
  exec setpriv --reuid=harvey --regid=harvey --init-groups env HOME=/home/harvey python -m harvey "$@"
fi
exec python -m harvey "$@"
