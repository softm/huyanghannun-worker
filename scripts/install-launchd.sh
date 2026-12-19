#!/bin/bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/huyanghannun"
plist="$HOME/Library/LaunchAgents/net.softm.huyanghannun.collect.plist"
python3 - "$plist" "$root" "$HOME" <<'PY'
import plistlib,sys
p,root,home=sys.argv[1:]
with open(p,'wb') as f:
    plistlib.dump(dict(Label='net.softm.huyanghannun.collect',ProgramArguments=['/bin/bash',root+'/scripts/collect-local.sh'],WorkingDirectory=root,StartCalendarInterval={'Weekday':1,'Hour':9,'Minute':0},StandardOutPath=home+'/Library/Logs/huyanghannun/collect.log',StandardErrorPath=home+'/Library/Logs/huyanghannun/error.log'),f)
PY
plutil -lint "$plist"
launchctl bootout "gui/$(id -u)" "$plist" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$plist"
