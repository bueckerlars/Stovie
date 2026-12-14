#!/bin/sh
# all (default): every process under supervisord. api | worker | health: a single process.
set -e
case "${1:-all}" in
  api) exec python -m stovie.bootstrap.api_main ;;
  worker) exec python -m stovie.bootstrap.worker_main ;;
  health) exec python -m stovie.bootstrap.health_main ;;
  all) exec supervisord -n -c /app/docker/supervisord.conf ;;
  *) echo "usage: api|worker|health|all" >&2; exit 2 ;;
esac
