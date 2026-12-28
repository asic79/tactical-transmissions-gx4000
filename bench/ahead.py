import re;DR,CU,PE=open('ahead.txt').read().split();s=open('emu.c').read()
i=s.index("/*AH*/");j=s.index("/*HA*/");s=s[:i]+"/*AH*/if(line==96&&started&&!ram[0x%s]){static int mn=99;int a=(int8_t)(ram[0x%s]-ram[0x%s]);if(a<mn){mn=a;if(a<12)fprintf(stderr,\"rows ready ahead of the marker: %%d at frame %%ld\\n\",a-1,fr);}}"%(PE,DR,CU)+s[j:];open('emu.c','w').write(s)
