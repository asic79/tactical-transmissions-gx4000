#include <math.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#define O 11
#define P 10
static const double AY[16]={0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0};
static void lpc(const float*y,int n,int c,double fl,double*a){double r[P+1]={0};for(int l=0;l<=P;l++)for(int i=-256;i<256-l;i++){int p=c+i,q=p+l;if(p<0||q>=n)continue;double w=.5+.5*cos(M_PI*i/256),v=.5+.5*cos(M_PI*(i+l)/256);r[l]+=y[p]*w*y[q]*v;}
 r[0]=r[0]*1.002+fl;double e=r[0],t[P+1];a[0]=1;for(int i=1;i<=P;i++)a[i]=0;for(int i=1;i<=P;i++){double k=-r[i];for(int j=1;j<i;j++)k-=a[j]*r[i-j];k/=e;memcpy(t,a,sizeof t);for(int j=1;j<i;j++)a[j]=t[j]+k*t[i-j];a[i]=k;e*=1-k*k;}}
// y = signal (AC part, for the masking model), u = wanted DAC value. minimise |E(z) A(z/g1)/A(z/g2)|^2
static double PRE=0,S0=0,S1=0;void setshelf(double a,double b){S0=a;S1=b;}void setpre(double p){PRE=p;}
int quant2(const float*u,const float*y,int n,uint8_t*out,int K,double g1,double g2){
 typedef struct{double c;float e[O],f[O];int bp;uint8_t l;}N;N*cur=calloc(K,sizeof(N)),*nx=malloc(sizeof(N)*K);int nc=1;int*bp=malloc(sizeof(int)*(size_t)n*K);uint8_t*lv=malloc((size_t)n*K);double a[O+1],b1[O+1],b2[O+1];float*yp=malloc(4*(size_t)n);for(int i=0;i<n;i++)yp[i]=y[i]-(i?PRE*y[i-1]:0);
 for(int i=0;i<n;i++){if(i%64==0){lpc(yp,n,i+32,1e-4,a);double p=1,q=1;double t1[O+1]={1},t2[O+1]={1};for(int j=1;j<=P;j++){p*=g1;q*=g2;t1[j]=a[j]*p;t2[j]=a[j]*q;}for(int j=1;j<=O;j++){b1[j]=t1[j]-S0*t1[j-1];b2[j]=t2[j]-S1*t2[j-1];}}
  int m=0;struct{double c,e,f;int k,q;}t[256];
  for(int k=0;k<nc;k++){double h=0;for(int j=0;j<O;j++)h+=b1[j+1]*cur[k].e[j]-b2[j+1]*cur[k].f[j];double want=u[i]-h;int j=0;while(j<14&&AY[j+1]<want)j++;
   for(int q=j;q<=j+1;q++){double e=AY[q]-u[i],f=e+h,c=cur[k].c+f*f;if(m<K||c<t[m-1].c){int p=m<K?m++:K-1;while(p&&t[p-1].c>c){t[p]=t[p-1];p--;}t[p].c=c;t[p].e=e;t[p].f=f;t[p].k=k;t[p].q=q;}}}
  for(int k=0;k<m;k++){N*s=&cur[t[k].k],*d=&nx[k];d->c=t[k].c-t[0].c;memcpy(d->e+1,s->e,4*(O-1));memcpy(d->f+1,s->f,4*(O-1));d->e[0]=t[k].e;d->f[0]=t[k].f;bp[(size_t)i*K+k]=t[k].k;lv[(size_t)i*K+k]=t[k].q;}
  N*z=cur;cur=nx;nx=z;nc=m;}
 int k=0;for(int i=n-1;i>=0;i--){out[i]=lv[(size_t)i*K+k];k=bp[(size_t)i*K+k];}free(cur);free(nx);free(bp);free(lv);return 0;}
