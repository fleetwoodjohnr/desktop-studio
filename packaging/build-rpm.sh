#!/usr/bin/env bash
# Run on the target Fedora release with rpm-build and the spec's BuildRequires.
# Build from a committed tree; optionally pass a tag or commit and output folder.
set -euo pipefail
cd "$(dirname "$0")/.."
ref=${1:-HEAD}
output=$(realpath -m "${2:-dist}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/SOURCES" "$output"
git show "$ref:packaging/desktop-studio.spec" > "$work/desktop-studio.spec"
version=$(rpmspec -q --srpm --qf '%{VERSION}' "$work/desktop-studio.spec")
prefix="desktop-studio-$version"
git archive --prefix="$prefix/" -o "$work/SOURCES/$prefix.tar.gz" "$ref" \
    README.md LICENSE bin desktop_studio extension packaging requirements-clive.txt
rpmbuild --define "_topdir $work" -bb "$work/desktop-studio.spec"
cp "$work"/RPMS/noarch/*.rpm "$output/"
