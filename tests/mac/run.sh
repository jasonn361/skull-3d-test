#!/bin/bash
# On a Mac: the app in Safari, or in the Safari of a simulated iPad, times itself (bench.js) and tells serve.mjs. Nothing here can fail the run: what went
# wrong stands in the results.   run.sh safari|ipad OUT.jsonl   (what to time: tests/mac/plan.txt, lines of: version steps section more)
set +e
kind=$1 out=$2 here=$(cd "$(dirname "$0")" && pwd) top=$(cd "$here/../.." && pwd) port=8123 pics=$(dirname "$out")
mkdir -p "$pics"; : > "$out"
note() { node -e 'console.log( JSON.stringify( { what: process.argv[ 1 ], data: require( "fs" ).readFileSync( 0, "utf8" ).trim().slice( 0, 3000 ) } ) )' "$1" >> "$out"; }
{ sw_vers -productVersion; sysctl -n machdep.cpu.brand_string hw.ncpu hw.memsize; system_profiler SPDisplaysDataType | grep -v '^$' | head -14; defaults read /Applications/Safari.app/Contents/Info CFBundleShortVersionString; } 2>&1 | note machine

# the versions, each in a folder of its own
folders=(next="$top")
while read -r name sha <&3; do [ -z "$name" ] && continue
  [ -f "$top/../v/$name/index.html" ] || { git -C "$top" fetch -q --depth 1 origin "$sha" && mkdir -p "$top/../v/$name" && git -C "$top" archive "$sha" | tar -x -C "$top/../v/$name"; }
  [ -f "$top/../v/$name/index.html" ] && folders+=("$name=$top/../v/$name") || echo "$name $sha not to be had" | note machine
done 3< "$here/versions.txt"
node "$here/serve.mjs" $port "$out" "${folders[@]}" > "$pics/serve.txt" 2>&1 & server=$!
trap 'kill $server' EXIT
sleep 1

waits() { # tag, seconds: until the page has said that it is done
  for ((i = 0; i < $2; i++)); do grep -q "\"tag\":\"$1\",\"what\":\"done\"" "$out" && return 0; sleep 1; done
  echo "$1: not done after $2 s" | note late; return 1
}
picture() { sips -s format jpeg -s formatOptions 30 -Z 640 "$1" --out "${1%.png}.jpg" > /dev/null 2>&1; }

if [ "$kind" = ipad ]; then
  xcrun simctl list runtimes | grep -i ios | tail -4 | note runtimes
  # the newest iPadOS that still runs on the 8th iPad (A12)
  for rt in $(xcrun simctl list runtimes available -j | node -e 'const r = JSON.parse( require( "fs" ).readFileSync( 0 ) ).runtimes.filter( ( x ) => /iOS/.test( x.identifier ) ).sort( ( a, b ) => b.version.localeCompare( a.version, "en", { numeric: true } ) ); console.log( r.map( ( x ) => x.identifier ).join( " " ) )'); do
    for type in iPad--8th-generation- iPad--9th-generation- iPad-Air--3rd-generation- iPad-mini--5th-generation-; do
      id=$(xcrun simctl create timing "com.apple.CoreSimulator.SimDeviceType.$type" "$rt" 2>> "$pics/create.txt") && break 2
    done
  done
  [ -z "$id" ] && { tail -5 "$pics/create.txt" | note "no simulated iPad"; exit 0; }
  echo "$type $rt" | note simulated
  t0=$(date +%s); xcrun simctl bootstatus "$id" -b > "$pics/boot.txt" 2>&1; echo "$(( $(date +%s) - t0 )) s" | note booted
  sleep 20
fi
# (a Mac that has just started is busy with itself)
sudo -n mdutil -a -i off > /dev/null 2>&1
for ((i = 0; i < 40; i++)); do load=$(sysctl -n vm.loadavg | awk '{ print $2 }'); [ "$(node -p "$load < 2 ? 1 : 0")" = 1 ] && break; sleep 3; done
echo "$load after $((i * 3)) s" | note load
n=0
while read -r name steps section more <&3; do [ -z "$name" ] && continue
  n=$((n + 1)) tag="$n-$name" url="/$name/index.html?section=$section&tag=$n-$name&bench=$steps$more"
  if [ "$kind" = ipad ]; then
    xcrun simctl terminate "$id" com.apple.mobilesafari > /dev/null 2>&1; sleep 2
    for try in 1 2 3; do   # (just after its start the simulated iPad may not take it)
      xcrun simctl openurl "$id" "http://localhost:$port$url" 2>&1 | grep . | note openurl
      for ((i = 0; i < 45; i++)); do grep -q "\"tag\":\"$tag\"" "$out" && break 2; sleep 1; done
    done
    waits "$tag" 300
    xcrun simctl io "$id" screenshot --type=png "$pics/$tag.png" > /dev/null 2>&1; picture "$pics/$tag.png"
  else
    pkill -x Safari; sleep 2
    defaults write com.apple.Safari ApplePersistenceIgnoreState -bool YES
    open -a Safari "http://localhost:$port/__wrap?w=810&h=1080&u=$(node -p 'encodeURIComponent( process.argv[ 1 ] )' "$url&dpr=2")" 2>&1 | note open
    waits "$tag" 300
    screencapture -x "$pics/$tag.png" > /dev/null 2>&1; picture "$pics/$tag.png"
  fi
done 3< "$here/plan.txt"
ls -la "$pics"/*.jpg 2>/dev/null | awk '{ print $5, $NF }' | note pictures
exit 0
