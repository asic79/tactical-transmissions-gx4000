# usage: all.sh trim_threshold
cd /home/claude/tx2; ./dump ../ps/ext/m.bin ../ps/ext/ay_85.bin r_fix.txt 1.1764706 fixed.raw /tmp/cc /tmp/ic.raw 0 0 0; rm -f /tmp/ic.raw; python3 trim.py $1
cd ..; export ALTKB=60 COPYKB=14 GM=.5; bash tx2/build.sh | grep -E "music banks|NOPs|differ|error"; cd tx2; python3 mktracker.py >/dev/null; rm -f tracker.xpr; ../tools/rasm tracker.asm -o tracker -s 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep -iE "error|far|total"; unset KEYS SHOTS; bash runt.sh 117700 2>&1 | tail -12; python3 clip.py
