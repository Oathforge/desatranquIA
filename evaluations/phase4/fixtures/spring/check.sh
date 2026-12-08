#!/bin/sh
# Run with sh check.sh. Requires existing Maven-cache jars; never downloads.
set -eu
: "${MAVEN_REPO:?Set MAVEN_REPO to the existing local Maven repository}"
version=6.2.15
classpath=
for artifact in spring-web spring-core; do
    jar="$MAVEN_REPO/org/springframework/$artifact/$version/$artifact-$version.jar"
    test -r "$jar"
    classpath="${classpath:+$classpath:}$jar"
done
output=$(mktemp -d)
trap 'rm -r -- "$output"' EXIT
javac --release 21 -cp "$classpath" -d "$output" HeartbeatController.java HeartbeatCheck.java
java -cp "$output:$classpath" HeartbeatCheck
