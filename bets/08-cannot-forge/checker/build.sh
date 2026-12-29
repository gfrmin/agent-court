#!/bin/sh
# Build the fast checker. Go toolchain only; no external modules.
set -e
cd "$(dirname "$0")"
go build -o jackfast .
echo "built ./jackfast"
