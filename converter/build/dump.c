#include "play.h"
// simulate DMA lists: A,C = one Amiga channel each through a volume table; B = LUT mix of the other two. 1 value per scanline
static const double AY[16]={0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0};
typedef struct{int s,p,k,vb,n,ls,le;uint8_t*q;float*z;}E;static E e[512];int ne;
#ifndef D0
#define D0 .5
#define D1 .5
#endif
static int near(double x){int b=0;for(int i=1;i<16;i++)if(fabs(AY[i]-x)<fabs(AY[b]-x))b=i;return b;}
static double volq(double r){if(r<.02)return 0;int k=(int)lrint(-20*log10(r/1.4641333)/1.9);if(k<0)k=0;if(k>14)k=14;return 1.4641333*pow(10,-k*1.9/20);}
int main(int n,char**v){load(v[1]);FILE*f=fopen(v[2],"rb");fread(&ne,4,1,f);for(int i=0;i<ne;i++){fread(&e[i],4,7,f);e[i].q=malloc(e[i].n);fread(e[i].q,1,e[i].n,f);e[i].z=malloc(4*e[i].n);fread(e[i].z,4,e[i].n,f);}fclose(f);
 static int route[484][3];/*A,C*/f=fopen(v[3],"r");for(int i=0;i<484;i++)fscanf(f,"%d %d",&route[i][0],&route[i][1]);fclose(f);
 double G=atof(v[4]);FILE*o=fopen(v[5],"wb"),*cs=fopen(v[6],"w"),*oi=fopen(v[7],"wb");double FBB=atof(v[8]),FBD=atof(v[9]);double clk=3546895,F=15625,acc=0;
 int en[4]={-1,-1,-1,-1};double pp[4]={0};int on[4]={0},lastv[4]={0},lasta[4]={0};
 while(1){int P=pos;if(!tick())break;acc+=F*2.5/bpm;int K=(int)acc;acc-=K;double st[4];int frac[4]={0},half[4]={0},act[4],volch=0;
  for(int c=0;c<4;c++){Pau*q=&pau[c];if(q->per<100)q->per=q->per?100:428;
   if(q->trig){q->trig=0;on[c]=1;}
   act[c]=q->on&&q->s>=0;
   if(act[c]){int b=-1;double bd=1e9;for(int i=0;i<ne;i++)if(e[i].s==q->s){double d=fabs(log((double)q->per/e[i].p));if(d<bd){bd=d;b=i;}}
     fetch(q);if(!q->on){act[c]=0;}
     // recompute position in the encoded copy from Paula's position (phase-exact at every tick)
     double sp=(q->start+q->pos)/(clk/e[b].p)*F/e[b].k; if(en[c]==b&&!((trigm>>c)&1)&&fabs(pp[c]-sp)<3)sp=pp[c];
     en[c]=b;pp[c]=sp;st[c]=(double)e[b].p/q->per/e[b].k;frac[c]=e[b].p!=q->per;half[c]=!frac[c]&&e[b].k==2;}
   if(q->vol!=lastv[c]||en[c]!=lasta[c]){volch|=1<<c;lastv[c]=q->vol;lasta[c]=en[c];}
   if(!q->vol)act[c]=0;}
  int A=route[P][0],C=route[P][1],b0=-1,b1=-1;for(int c=0;c<4;c++)if(c!=A&&c!=C){if(b0<0)b0=c;else b1=c;}
  double rat[4];for(int c=0;c<4;c++)rat[c]=en[c]<0?0:16.0*pau[c].vol/e[en[c]].vb;
  double r0=volq(rat[b0]*G),r1=volq(rat[b1]*G);
  uint8_t tA[16],tC[16],lut[2][256];int BL=atoi(v[10]);double bi=AY[BL];for(int i=0;i<16;i++){tA[i]=near(bi+(AY[i]-bi)*rat[A]);tC[i]=near(bi+(AY[i]-bi)*rat[C]);}
  for(int i=0;i<256;i++){double x=bi+(AY[i>>4]-bi)*r0+(AY[i&15]-bi)*r1;int j=0;while(j<14&&AY[j+1]<=x)j++;double fr=(x-AY[j])/(AY[j+1]-AY[j]);if(x<=0)fr=0;if(x>=1)fr=1;lut[0][i]=j+(fr>D0);lut[1][i]=j+(fr>D1);}
  // CPU model, NOPs per output line
  double cost=0;for(int z=0;z<2;z++){int c=z?C:A;cost+=!act[c]?2.5:frac[c]?18:half[c]?6.75:9.5;}
  int na=act[b0]+act[b1];cost+=na==2?20.5+2.5:na==1?9.5:2.5;if(act[b0]&&frac[b0])cost+=17;if(act[b1]&&frac[b1])cost+=17;if(na==2){if(half[b0])cost+=4;if(half[b1])cost+=4;}
  int vt=0;if(volch>>A&1)vt+=512;if(volch>>C&1)vt+=512;if((volch>>b0|volch>>b1)&1)vt+=512;
  {static FILE*D;if(!D)D=fopen("/home/claude/tx2/state.bin","wb");int hd[4]={P,A,C,trigm};fwrite(hd,4,4,D);for(int c=0;c<4;c++){int g=act[c]?en[c]:-1;double d3[3]={pp[c],act[c]?st[c]:0,c==A||c==C?rat[c]:volq(rat[c]*G)};int pv[2]={g,pau[c].vol};fwrite(pv,4,2,D);fwrite(d3,8,3,D);}}
  fprintf(cs,"%d %.2f %d %d %d\n",P,cost,vt,frac[A]*act[A]+frac[C]*act[C],frac[b0]*act[b0]+frac[b1]*act[b1]);
  for(int i=0;i<K;i++){int x[4];float id[4]={0};for(int c=0;c<4;c++){x[c]=BL;if(act[c]){E*z=&e[en[c]];int ip=(int)(pp[c]+1e-9);if(z->ls>=0&&ip>=z->le){pp[c]-=z->le-z->ls;ip=(int)pp[c];}x[c]=ip<z->n?z->q[ip]:BL;id[c]=ip<z->n?z->z[ip]*rat[c]:0;pp[c]+=st[c];}}
   uint8_t w[3]={tA[x[A]],lut[i&1][x[b0]<<4|x[b1]],tC[x[C]]};static int la[3],ct[3];for(int z=0;z<3;z++){int dead=z==0?!act[A]:z==2?!act[C]:!act[b0]&&!act[b1];if(dead){if(la[z]!=BL&&++ct[z]>=5){la[z]+=la[z]<BL?1:-1;ct[z]=0;}w[z]=la[z];}else la[z]=w[z];}
 /* FB: first-order error feedback in the player */
 if(FBB&&(act[b0]||act[b1])){static double er;double u=AY[x[b0]]*rat[b0]*G+AY[x[b1]]*rat[b1]*G,want=u-FBB*er;if(want<0)want=0;w[1]=near(want);er=AY[w[1]]-u; if(er>.15)er=.15;if(er<-.15)er=-.15;}
 if(FBD)for(int z=0;z<2;z++){int c=z?C:A;static double ed[2];if(!act[c]||fabs(rat[c]-1)<.01){ed[z]=0;continue;}double u=AY[x[c]]*rat[c],want=u-FBD*ed[z];if(want<0)want=0;w[z*2]=near(want);ed[z]=AY[w[z*2]]-u;if(ed[z]>.15)ed[z]=.15;if(ed[z]<-.15)ed[z]=-.15;}
 float I[3]={id[A],(id[b0]+id[b1])*G,id[C]};fwrite(I,4,3,oi);fwrite(w,1,3,o);}
  for(int c=0;c<4;c++){Pau*q=&pau[c];q->pos+=clk/q->per*K/F;fetch(q);}
 }}
