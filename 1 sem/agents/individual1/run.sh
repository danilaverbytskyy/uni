#!/usr/bin/env bash
set -euo pipefail

project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
jar="$project/../lab2/lib/jade.jar"
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
cd "$build"
mkdir classes
java_bin=
if [[ -n "${JAVA_HOME:-}" ]]; then
    java_bin="$JAVA_HOME/bin/"
fi
"${java_bin}javac" -encoding UTF-8 -cp "$jar" -d classes "$project"/src/credit/*.java
"${java_bin}java" -Dcredit.port="${CREDIT_PORT:-1107}" -cp "classes:$jar" credit.CreditSimulation "$@"
