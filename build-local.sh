#!/usr/bin/env bash
# Test-build Chameleon Tweaks packages on this computer, from the apps' local git folders (including uncommitted changes).
# Usage: ./build-local.sh [package ...]   (default: all packages)
# The RPMs land in build/RPMS/noarch/. The real builds run on the openSUSE Build Service.
set -euo pipefail

here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
projects="$(dirname -- "$here")"

# Package name -> the app's git folder next to this project
declare -A source_dir=(
    [chameleon-updater]="$projects/chameleon-updater"
    [chameleon-tweaks]="$here"
    [chameleon-resolve-helper]="$projects/Chameleon-Resolve-Helper"
    [chameleon-usb]="$projects/chameleon-usb"
    [chameleon-carry]="$projects/chameleon-carry"
    [chameleon-xterm]="$projects/chameleon-xterm"
    [chameleon-screen]="$projects/chameleon-screen"
    [chameleon-sounds]="$projects/chameleon-sounds"
    [chameleon-monitors]="$projects/chameleon-monitors"
    [chameleon-partitioner]="$projects/chameleon-partitioner"
)

packages=("$@")
[[ ${#packages[@]} -eq 0 ]] && packages=("${!source_dir[@]}")

top="$here/build"
mkdir -p "$top"/{SOURCES,SPECS,BUILD,RPMS,SRPMS}

for pkg in "${packages[@]}"; do
    spec="$here/packages/$pkg/$pkg.spec"
    src="${source_dir[$pkg]:-}"
    [[ -f "$spec" && -n "$src" ]] || { echo "Unknown package: $pkg"; exit 1; }
    version="$(rpmspec -q --srpm --qf '%{version}' "$spec" 2>/dev/null)"
    upstream="$(basename -- "$src")"
    # Include uncommitted changes to tracked files (git stash create makes a commit without touching anything)
    tree="$(git -C "$src" stash create)"
    if [[ -n "$tree" ]]; then
        echo "Note: building $src with its uncommitted changes."
    else
        tree=HEAD
    fi
    # The archive gets the file name the spec expects (Source0's "#/name", else its last part)
    source0="$(rpmspec -P "$spec" 2>/dev/null | awk '/^Source0:/ && !n++ {print $2}')"
    tarball="${source0##*/}"
    tarball="${tarball##*#}"
    git -C "$src" archive --format=tar.gz --prefix="$upstream-$version/" \
        -o "$top/SOURCES/$tarball" "$tree"
    cp "$spec" "$top/SPECS/"
    rpmbuild --define "_topdir $top" -ba "$top/SPECS/$pkg.spec"
done

echo
find "$top/RPMS" "$top/SRPMS" -name '*.rpm' -newer "$top/SPECS" -printf '%p\n' 2>/dev/null || true
