#!/bin/sh -e

BASEDIR=$(realpath "$(dirname "$0")")
ROOTDIR=$(realpath "$BASEDIR/..")
UTILITY="$ROOTDIR/build/src/main"
TESTDIR="$ROOTDIR/test"
CHECKER="$BASEDIR/checker.py"

python3 "$CHECKER" "$UTILITY" "$TESTDIR"
