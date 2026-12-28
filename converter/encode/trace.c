#include "play.h"
int main(int n,char**v){load(v[1]);FILE*o=fopen(v[2],"wb");double clk=3546895;
 while(1){int p=pos,r=row;if(!tick())break;int rec[26];rec[0]=p;rec[1]=r;double dt=2.5/bpm;
  for(int c=0;c<4;c++){Pau*q=&pau[c];int*z=rec+2+c*6;fetch(q);z[0]=q->on?q->s:-1;z[1]=q->per;z[2]=q->vol;z[3]=trigm>>c&1;z[4]=q->start+(int)q->pos;z[5]=ch[c].c[2]&15;
   if(q->per)q->pos+=clk/q->per*dt;fetch(q);}
  fwrite(rec,4,26,o);}
}
