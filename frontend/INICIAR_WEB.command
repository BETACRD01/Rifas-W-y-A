#!/bin/zsh
cd -- "${0:A:h}"
if /usr/bin/curl -fsS --max-time 3 http://127.0.0.1:8020/demo/session >/dev/null 2>&1; then
  /usr/bin/open http://127.0.0.1:8020/
  exit 0
fi
python3 server.py --port 8020 &
web_pid=$!
trap 'kill "$web_pid" 2>/dev/null' EXIT INT TERM
for intento in {1..90}; do
  if /usr/bin/curl -fsS --max-time 2 http://127.0.0.1:8020/demo/session >/dev/null 2>&1; then
    /usr/bin/open http://127.0.0.1:8020/
    wait "$web_pid"
    exit $?
  fi
  if ! kill -0 "$web_pid" 2>/dev/null; then
    wait "$web_pid"
    exit $?
  fi
  sleep 1
done
print "La API externa todavía no está disponible. Revisa la conexión y las credenciales de integración."
exit 1
