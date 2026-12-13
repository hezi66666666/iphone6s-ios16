#!/bin/sh
# Experimental TSMC (N66mAP) entry point. The upstream profile has not been
# run on a TSMC phone; keep n66ap.sh for the verified Samsung path.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export N66_BOARD=n66map
exec "$ROOT/n66ap.sh" "$@"
