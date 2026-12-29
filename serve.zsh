cd "${0:A:h}"
pid=".server.pid"

if [[ -f "$pid" ]]; then
	kill "$(cat .server.pid)" && rm .server.pid
	echo "Server terminated"
else
	python -m http.server --directory docs --bind 127.0.0.1 >/dev/null 2>&1 &
	echo $! > .server.pid
	echo "Server started"
fi