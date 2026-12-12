#!/bin/sh
# Build a subject cover in the academy identity.
#   tools/make_cover.sh "النقود والبنوك" "الفرقة الثالثة" assets/covers/money-and-banking.png
set -e
cd "$(dirname "$0")/.."
TITLE="$1"; YEAR="$2"; OUT="$3"
[ -n "$OUT" ] || { echo "usage: tools/make_cover.sh TITLE YEAR OUT.png"; exit 2; }
if [ ! -f /tmp/logo-emblem.png ]; then
  /opt/instinct/media/bin/mutool draw -o /tmp/logo-emblem.png -r 400 assets/brand/logo.svg
fi
python3 tools/cover_book.py --title "$TITLE" --year "$YEAR" --logo /tmp/logo-emblem.png --out "$OUT"
