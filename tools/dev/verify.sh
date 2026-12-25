#!/bin/zsh
# macOS. Build with checks, run the game on the player's mod list to the marker, stop it, restore the mod list, print our lines.
# Refuses to start while the game is running.
cd "${0:A:h}/../.."; MARK=${1:-VERIFY firstLaunchDialog}
C="$HOME/Library/Application Support/RimWorld/Config/ModsConfig.xml"; L="$HOME/Library/Application Support/Ludeon Studios/RimWorld by Ludeon Studios/Logs/Player.log"; B=$(mktemp)
pgrep -f "RimWorld.app/Contents/MacOS/RimWorld" >/dev/null && { echo "GAME RUNNING, not touching it"; exit 1; }
O=$(cd src/Ukrainify && dotnet build -c Release -p:DefineConstants=UKRAINIFY_VERIFY 2>&1); echo "$O" | grep -q "Build succeeded" || { echo "$O" | grep " error " | sort -u; exit 1; }
cp -p "$C" $B; grep -q ukrainify "$C" || python3 -I -c "
import sys;p=sys.argv[1];s=open(p,encoding='utf-8').read();assert s.count('</activeMods>')==1
open(p,'w',encoding='utf-8').write(s.replace('  </activeMods>','    <li>iskamele.ukrainify.rimworld</li>\n  </activeMods>'))" "$C"
M=$(head -2 "$L" | tail -1); open "steam://rungameid/294100"
for i in $(seq 1 300); do sleep 1; [ "$(head -2 "$L" | tail -1)" != "$M" ] && grep -qE "$MARK|static constructor of Ukrainify" "$L" && break; done
pkill -f "RimWorld.app/Contents/MacOS/RimWorld"; while pgrep -f "RimWorld.app/Contents/MacOS/RimWorld" >/dev/null; do sleep 0.3; done
cp -p $B "$C" && echo "mod list restored"
grep "\[Ukrainify\]" "$L" | sed 's/.*\[Ukrainify\] //' | cut -c1-300; echo "our errors: $(grep -A8 ' ERROR ' "$L" | grep -ci 'at Ukrainify\|\[Ukrainify\]\|constructor of Ukrainify')"
(cd src/Ukrainify && dotnet build -c Release 2>&1 | grep -E " error |Build succeeded" | sort -u)
