#!/bin/sh
# all (default): both processes under supervisord. api | health: a single process.
set -e
case "${1:-all}" in
  api) exec python -m stovie.bootstrap.api_main ;;
  health) exec python -m stovie.bootstrap.health_main ;;
  all) exec /opt/supervisor/bin/supervisord -n -c /app/docker/supervisord.conf ;;
  *) echo "usage: api|health|all" >&2; exit 2 ;;
esac
