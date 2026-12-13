#!/usr/bin/env bash
set -euo pipefail

dry_run=false
if [[ "${1:-}" == "--dry-run" ]]; then
    dry_run=true
fi

move_file() {
    local file="$1"
    local dest="$2"
    if $dry_run; then
        echo "[DRY RUN] mv -- $file $dest/"
    else
        mkdir -p "$dest"
        mv -v -- "$file" "$dest/"
    fi
}

for f in 0620_*_qp_*.txt; do
    [[ -e "$f" ]] || continue

    if [[ "$f" =~ ^0620_[msw]([0-9]{2})_qp_([1-6])[0-9]?\.txt$ ]]; then
        year=$((10#${BASH_REMATCH[1]}))
        paper="${BASH_REMATCH[2]}"

        if (( year < 16 )); then
            # Pre-2016: 1 = Joint MCQ, 3 = Extended Theory, 6 = ATP
            case "$paper" in
                1) move_file "$f" "paper2" ;;
                3) move_file "$f" "paper4" ;;
                6) move_file "$f" "paper6" ;;
            esac
        else
            # 2016+: 2 = Extended MCQ, 4 = Extended Theory, 6 = ATP
            case "$paper" in
                2) move_file "$f" "paper2" ;;
                4) move_file "$f" "paper4" ;;
                6) move_file "$f" "paper6" ;;
            esac
        fi
    fi
done
