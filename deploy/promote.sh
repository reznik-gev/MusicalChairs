#!/usr/bin/env bash
# Promote a release candidate's bundle to its release (docs/0161): the same images the candidate was
# tested with, in a new wrapper. Nothing is built or pulled.
#   deploy/promote.sh <candidate.tar.gz> <version> <notes-file> [out-dir]   # out-dir: ./dist
#   deploy/promote.sh dist/musical-chairs-1.2.0-rc.2.tar.gz 1.2.0 notes.md dist
# <version> must be the candidate's version without its -rc.N. The candidate's .sha256 must lie
# next to it. Checks the .sha256 and the bundle's SHA256SUMS, loads the candidate's images and tags
# Musical Chairs' own <version>, then deploy/bundle.sh assembles musical-chairs-<version>.tar.gz
# with the third-party images (PostGIS) copied from the candidate as they are. Only the file name,
# VERSION, .env.example, README.md and the release notes change.
#
# Then it proves the images are the same: each image's ID in the new bundle must equal the
# candidate's. The ID is the hash of the image's configuration, which names the hash of every
# layer. An image file differs only in the tag written inside it, so its line in SHA256SUMS
# changes. The comparison goes to stdout and the GitHub job summary when there is one. Needs
# Docker, jq and sha256sum.
set -euo pipefail

usage="usage: deploy/promote.sh <candidate.tar.gz> <version> <notes-file> [out-dir]"
candidate="$(realpath "${1:?$usage}")"
version="${2:?$usage}"
notes="$(realpath "${3:?$usage}")"
out="${4:-dist}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

# image_id <image file>: the ID of the image in a `docker save` file, from its manifest.json. Docker
# names the configuration "<id>.json", or "blobs/sha256/<id>" with the containerd image store.
image_id() {
  tar -xOf "$1" manifest.json | jq -r '.[0].Config' | sed -E 's#^blobs/sha256/##; s#\.json$##'
}
# image_tag <image file>: the tag written inside it, e.g. musical-chairs-api:1.2.0-rc.2.
image_tag() { tar -xOf "$1" manifest.json | jq -r '.[0].RepoTags[0]'; }

echo "== Check the candidate"
[[ -f "$candidate.sha256" ]] || fail "no $(basename "$candidate").sha256 next to the candidate"
(cd "$(dirname "$candidate")" && sha256sum -c "$(basename "$candidate").sha256")
mkdir "$work/candidate"
tar -C "$work/candidate" -xzf "$candidate"
from_dir="$(find "$work/candidate" -mindepth 1 -maxdepth 1 -type d -name 'musical-chairs-*')"
(cd "$from_dir" && sha256sum --quiet -c SHA256SUMS) && echo "ok: SHA256SUMS"
from="$(cat "$from_dir/VERSION")"
[[ "$from" =~ ^(.+)-rc\.[0-9]+$ && "${BASH_REMATCH[1]}" == "$version" ]] ||
  fail "$from isn't a release candidate of $version: promote vX.Y.Z-rc.N to X.Y.Z"

echo "== Load $from's images and tag Musical Chairs' $version"
declare -A candidate_ids
for file in "$from_dir"/images/*.tar; do
  tag="$(image_tag "$file")"
  candidate_ids["$(basename "$file")"]="$(image_id "$file")"
  docker load -q -i "$file" >/dev/null
  if [[ "$tag" == musical-chairs-*:"$from" ]]; then
    docker tag "$tag" "${tag%:*}:$version"
    echo "$tag -> ${tag%:*}:$version"
  else
    echo "$tag, as it is"
  fi
done

echo "== Assemble musical-chairs-$version.tar.gz"
"$root/deploy/bundle.sh" --images-from "$from_dir/images" "$version" "$notes" "$out"
out="$(cd "$out" && pwd)"

echo "== The images are the candidate's"
mkdir "$work/release"
tar -C "$work/release" -xzf "$out/musical-chairs-$version.tar.gz" "musical-chairs-$version/images"
table="| Image | $from | $version | |"$'\n'"|---|---|---|---|"
same=true
checked=0
for file in "$work/release/musical-chairs-$version/images"/*.tar; do
  tag="$(image_tag "$file")"
  # musical-chairs-api_1.2.0.tar was musical-chairs-api_1.2.0-rc.2.tar; postgis_postgis_18-3.7.tar
  # keeps its name.
  name="$(basename "$file")"
  [[ "$tag" == musical-chairs-* ]] && name="${tag%:*}_$from.tar"
  was="${candidate_ids[$name]:-}"
  now="$(image_id "$file")"
  mark="same"
  if [[ -z "$was" || "$was" != "$now" ]]; then
    mark="**different**"
    same=false
  fi
  table+=$'\n'"| \`${tag%:*}\` | \`${was:-missing}\` | \`$now\` | $mark |"
  checked=$((checked + 1))
done
((checked == ${#candidate_ids[@]})) || {
  same=false
  table+=$'\n'"| ($checked images in $version, ${#candidate_ids[@]} in $from) | | | **different** |"
}
echo "$table"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  {
    echo "### $version is $from, promoted (docs/0161)"
    echo
    echo "Image IDs, the hash of each image's configuration and so of every layer:"
    echo
    echo "$table"
  } >>"$GITHUB_STEP_SUMMARY"
fi
$same || fail "the images of musical-chairs-$version.tar.gz aren't $from's"
echo "Promoted $from to $version: $out/musical-chairs-$version.tar.gz"
