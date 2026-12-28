cp tracker.sym example.sym; bash setprobe.sh; U0=$(awk '/^UPD0 /{print $2}' tracker.sym | tr -d '#'); U1=$(awk '/^UPD1 /{print $2}' tracker.sym | tr -d '#')
timeout 580 ./emu tracker.xpr $U0 $U1 $1 /tmp/z.raw /tmp/z.cost 0 irq /tmp/ram.bin
