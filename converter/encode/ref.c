#include "play.h"
// reference: 4 channel dumps (int16, box-averaged from 4x) at 46875 Hz + stats
int main(int n,char**v){load(v[1]);double fs=46875,OS=4,clk=3546895;FILE*o=fopen(v[2],"wb"),*pf=fopen(v[3],"w");double acc=0;long N=0;
 int ext[256];double maxr[256]={0},minr[256];memset(ext,0,sizeof ext);for(int i=0;i<256;i++)minr[i]=1e9;long miss=0;
 int lp=-1;double T=0;
 while(1){int p0=pos,r0=row;if(pos!=lp){fprintf(pf,"%d %.3f\n",pos,N/fs);lp=pos;}if(!tick())break;
  double tl=fs*2.5/bpm;acc+=tl;int k=(int)acc;acc-=k;
  for(int i=0;i<k;i++){int16_t f[4];for(int c=0;c<4;c++){Pau*q=&pau[c];double a=0;if(q->per<100)q->per=q->per?100:0;double st=q->per?clk/q->per/fs/OS:0;
    for(int z=0;z<OS;z++){a+=fetch(q);q->pos+=st;}
    if(q->on&&q->s>=0&&q->vol){int e=q->start+(int)q->pos;if(e>ext[q->s])ext[q->s]=e;double r=clk/q->per;if(r>maxr[q->s])maxr[q->s]=r;if(r<minr[q->s])minr[q->s]=r;}
    f[c]=(int)(a/OS*q->vol);}
   fwrite(f,2,4,o);N++;}}
 fprintf(stderr,"seconds %.1f\n",N/fs);
 FILE*e=fopen(v[4],"w");for(int i=0;i<nsmp;i++)fprintf(e,"%d %d %d %.0f %.0f\n",i,slen[i],ext[i],minr[i],maxr[i]);}
