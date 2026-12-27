#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

termux=/data/data/com.termux/files/usr/bin
export PATH="$termux:/system/bin"
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
script="$root/keep_study_site_alive.sh"
action="${1:-start}"
port="${2:-8000}"
if [[ ! "$port" =~ ^[1-9][0-9]{0,4}$ ]] || ((port > 65535)); then
    printf 'Invalid port: %s\n' "$port" >&2
    exit 2
fi

session="cambridge-$port"
runtime="${termux%/bin}/tmp/cambridge"
mkdir -p -m 700 -- "$runtime"
tmux_socket="$runtime/tmux"
case "$action" in
    start)
        termux-wake-lock
        am startservice --user "${TERMUX__USER_ID:-0}" \
            -n com.termux/com.termux.app.TermuxService \
            -a com.termux.service_execute \
            -d "com.termux.file://$script" \
            --esa com.termux.execute.arguments "detach,$port" \
            --ez com.termux.execute.background true
        ;;
    detach)
        if ! tmux -S "$tmux_socket" has-session -t "=$session" 2>/dev/null; then
            printf -v command '%q %q %q' "$termux/bash" "$script" serve
            tmux -S "$tmux_socket" new-session -d -s "$session" -c "$root" "$command $port"
        fi
        ;;
    serve)
        while true; do
            python3 -B -m http.server "$port" --bind 127.0.0.1 --directory "$root" || true
            sleep 3
        done
        ;;
    status)
        tmux -S "$tmux_socket" has-session -t "=$session"
        curl --fail --silent --show-error --head --output /dev/null --max-time 3 \
            "http://127.0.0.1:$port/omars_studies/chemistry/"
        printf 'Cambridge session is running at http://127.0.0.1:%s/\n' "$port"
        ;;
    stop)
        tmux -S "$tmux_socket" kill-session -t "=$session"
        ;;
    *)
        printf 'Usage: %s [start|status|stop] [port]\n' "$0" >&2
        exit 2
        ;;
esac
