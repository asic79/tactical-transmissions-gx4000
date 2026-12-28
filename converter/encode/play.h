// Port of the replayer in Tactical Transmissions (PT2.3 derivative), driven one CIA tick at a time
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
typedef struct{int len,ft,vol,rep,rl,smp;}Ins;
static Ins ins[256];static int nins,nsmp,npos;static int8_t*smp[256];static int slen[256];
static uint8_t pat[484][1024];static int16_t ptab[16*36+36];
typedef struct{ // paula side
  int s,start,len; int ls,ll; /*latched next*/ int on; double pos; int per,vol; int trig; int cs; }Pau;
typedef struct{uint8_t c[4];int s,start,len,ft,vol,ls,rl,period,wper,tpd,tps,tpw,vibc,vibp,trc,trp,gli,wave,so,lpp,lpc,in,volout;}Ch;
static Ch ch[4];static Pau pau[4];static int speed,cnt,pos,row,bpm,pdt,pdt2,pbrk,pbf,pjf,trigm,setm;
static const uint8_t vt[32]={0,24,49,74,97,120,141,161,180,197,212,224,235,244,250,253,255,253,250,244,235,224,212,197,180,161,141,120,97,74,49,24};
static void load(const char*f){FILE*h=fopen(f,"rb");int x[6];fread(x,4,3,h);nins=x[0];nsmp=x[1];npos=x[2];
 for(int i=0;i<nins;i++)fread(&ins[i+1],4,6,h);
 for(int i=0;i<nsmp;i++){fread(&slen[i],4,1,h);smp[i]=calloc(slen[i]+4,1);fread(smp[i],1,slen[i],h);}
 fread(pat,1024,484,h);fread(ptab,2,16*36,h);fclose(h);speed=6;cnt=5;bpm=133;row=0;
 for(int i=0;i<4;i++){ch[i].s=-1;pau[i].s=-1;}}
static void trig(int c){Ch*p=&ch[c];Pau*q=&pau[c];q->s=p->s;q->start=p->start;q->len=p->len*2;if(q->len<=0)q->len=2;q->pos=0;q->on=1;q->ls=p->ls;q->ll=p->rl*2;q->cs=0;trigm|=1<<c;q->trig=1;}
static void volr(Ch*p,int up,int dn){if(up){p->vol+=up;if(p->vol>64)p->vol=64;}else{p->vol-=dn;if(p->vol<0)p->vol=0;}p->volout=p->vol;}
static void porta(Ch*p,int up,int d){p->period+=up?-d:d;if(up&&p->period<113)p->period=113;if(!up&&p->period>856)p->period=856;p->wper=p->period;}
static void toneporta(Ch*p){if(!p->tpw)return;if(!p->tpd){p->period+=p->tps;if(p->tpw<=p->period){p->period=p->tpw;p->tpw=0;}}else{p->period-=p->tps;if(p->tpw>=p->period){p->period=p->tpw;p->tpw=0;}}
 int v=p->period;if(p->gli&15){int i=0;while(i<36&&v<ptab[p->ft*36+i])i++;if(i>35)i=35;v=ptab[p->ft*36+i];}p->wper=v;}
static int wave(int w,int ph,int sg){int i=(ph>>2)&31;if(!w)return vt[i];i<<=3;if(w==1)return sg&128?255-i:i;return 255;}
static void vib(Ch*p){int d=wave(p->wave&3,p->vibp,p->vibp)*(p->vibc&15)>>7;p->wper=p->vibp&128?p->period-d:p->period+d;p->vibp=(p->vibp+((p->vibc>>2)&0x3c))&255;}
static void ecmd(int c){Ch*p=&ch[c];int a=p->c[3]&15;switch(p->c[3]>>4){
 case 1:if(!cnt)porta(p,1,a);break;case 2:if(!cnt)porta(p,0,a);break;case 3:p->gli=a;break;case 4:p->wave=(p->wave&0xf0)|a;break;case 5:p->ft=a;break;
 case 6:if(cnt)break;if(!a){p->lpp=row;break;}if(!p->lpc)p->lpc=a;else if(!--p->lpc)break;pbrk=p->lpp;pbf=1;break;
 case 7:p->wave=(p->wave&15)|a<<4;break;
 case 9:if(!a)break;if(!cnt&&(((p->c[0]<<8|p->c[1])&0xfff)))break;if(cnt%a==0)trig(c);break;
 case 10:if(!cnt)volr(p,a,0);break;case 11:if(!cnt)volr(p,0,a);break;case 12:if(cnt==a){p->vol=0;p->volout=0;}break;
 case 13:if(cnt==a&&(p->c[0]||p->c[1]))trig(c);break;
 case 14:if(!cnt&&!pdt2)pdt=a+1;break;}}
static void more(int c){Ch*p=&ch[c];int a=p->c[3];switch(p->c[2]&15){
 case 9:if(a)p->so=a;{int o=p->so<<7;if(o<p->len){p->len-=o;p->start+=o*2;}else p->len=1;}break;
 case 11:pbrk=0;pjf=1;break;case 13:{int r=(a>>4)*10+(a&15);pbrk=r>63?0:r;pjf=1;}break;
 case 14:ecmd(c);break;case 15:cnt=0;if(a<32)speed=a;else bpm=a;break;case 12:if(a>64)a=64;p->vol=p->volout=a;break;default:p->wper=p->period;}}
static void settp(Ch*p,int n){int i=0;while(i<36&&n<ptab[p->ft*36+i])i++;if(i>35)i=35;if((p->ft&8)&&i)i--;n=ptab[p->ft*36+i];p->tpw=n;p->tpd=0;if(n==p->period)p->tpw=0;else if(n<p->period)p->tpd=1;}
static void rowch(int c){Ch*p=&ch[c];if(!(p->c[0]|p->c[1]|p->c[2]|p->c[3]))p->wper=p->period;
 memcpy(p->c,&pat[pos][row*16+c*4],4);int i=(p->c[0]&0xf0)|p->c[2]>>4;
 if(i&&i<=nins){setm|=1<<c;Ins*I=&ins[i];p->in=i;p->s=I->smp;p->start=0;p->ft=I->ft&15;p->vol=p->volout=I->vol;p->rl=I->rl;
  if(I->rep){p->ls=I->rep*2;p->len=I->rep+I->rl;}else{p->ls=I->rl>1?0:-1;p->len=I->len;}}
 int n=(p->c[0]<<8|p->c[1])&0xfff,e=p->c[2]&15;if(!n){more(c);return;}
 if(e==14&&p->c[3]>>4==5)p->ft=p->c[3]&15;else if(e==3||e==5){settp(p,n);more(c);return;}else if(e==9)more(c);
 int k=0;while(k<36&&n<ptab[k])k++;if(k>35)k=35;p->period=ptab[p->ft*36+k];
 if(e==14&&p->c[3]>>4==13){more(c);return;}
 if(!(p->wave&4))p->vibp=0;if(!(p->wave&64))p->trp=0;p->wper=p->period;trig(c);more(c);}
static void fx(int c){Ch*p=&ch[c];int e=p->c[2]&15,a=p->c[3];if(!e&&!a){p->wper=p->period;return;}
 switch(e){case 0:{int t=cnt%3;int o=t==0?0:t==1?a>>4:a&15;if(!t){p->wper=p->period;break;}for(int i=0;i<36;i++)if(p->period>=ptab[p->ft*36+i]){int j=i+o;p->wper=j<36?ptab[p->ft*36+j]:p->wper;break;}}break;
 case 1:porta(p,1,a);break;case 2:porta(p,0,a);break;case 3:if(a){p->tps=a;p->c[3]=0;}toneporta(p);break;
 case 4:if(a&15)p->vibc=(p->vibc&0xf0)|(a&15);if(a&0xf0)p->vibc=(p->vibc&15)|(a&0xf0);vib(p);break;
 case 5:toneporta(p);volr(p,a>>4,a&15);break;case 6:vib(p);volr(p,a>>4,a&15);break;case 14:ecmd(c);break;
 case 7:{if(a&15)p->trc=(p->trc&0xf0)|(a&15);if(a&0xf0)p->trc=(p->trc&15)|(a&0xf0);int d=wave((p->wave>>4)&3,p->trp,p->vibp)*(p->trc&15)>>6;int v=p->vol+(p->trp&128?-d:d);p->volout=v<0?0:v>64?64:v;p->trp=(p->trp+((p->trc>>2)&0x3c))&255;p->wper=p->period;}break;
 case 10:p->wper=p->period;volr(p,a>>4,a&15);break;default:p->wper=p->period;}}
static int nextpos=-1;
static int tick(void){ // returns 0 at the end
 trigm=setm=0;if(pos>=npos)return 0;cnt++;
 int newp=0;
 if(cnt<speed){for(int c=0;c<4;c++)fx(c);if(pjf)newp=1;}
 else{cnt=0;if(!pdt2){for(int c=0;c<4;c++)rowch(c);}else for(int c=0;c<4;c++)fx(c);
  row++;if(pdt){pdt2=pdt;pdt=0;}if(pdt2){if(--pdt2)row--;}
  if(pbf){pbf=0;row=pbrk;pbrk=0;}
  if(row>=64||pjf)newp=1;}
 int pp=pos;if(newp){row=pbrk;pbrk=0;pjf=0;pos++;}
 for(int c=0;c<4;c++){Pau*q=&pau[c];q->per=ch[c].wper;q->vol=ch[c].volout;if((setm|trigm)>>c&1){q->ls=ch[c].ls;q->ll=ch[c].rl*2;}}
 (void)pp;return 1;}
static inline int fetch(Pau*q){ // current byte; handles loop swap
 if(!q->on||q->s<0)return 0;
 while(q->pos>=q->len){q->pos-=q->len;if(q->ls<0||q->ll<=2){q->on=0;return 0;}q->cs=1;q->start=q->ls;q->len=q->ll;}
 int i=q->start+(int)q->pos;return i<slen[q->s]?smp[q->s][i]:0;}
