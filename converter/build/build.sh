export ALTKB=60 COPYKB=14 GM=.5
cd /home/claude; python3 tx2/compile.py | grep -E "before|copies|rendered|Err"; python3 tx2/grammar.py | grep verified; cd tx2; python3 pack.py | grep -E "music banks|verified"; python3 expect.py; ../tools/rasm example.asm -o example -s 2>&1 | sed 's/\x1b\[[0-9;]*m//g'| grep -iE "error|player"; bash run3.sh 117830; python3 ex2.py; cp /tmp/z.cost cost_base.txt
