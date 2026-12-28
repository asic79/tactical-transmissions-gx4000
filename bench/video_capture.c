// Plus/GX4000 test bench: Z80 with CPC NOP timing, cartridge banking (3 x 512K), ASIC sound DMA -> AY volumes
#include "/home/claude/rasm/z80-master/z80.c"
#include <stdlib.h>
static int zz;static uint8_t ram[65536],rom[96][16384];static int nrom,blk,ub,rmr,rmr2=0xA0;static z80 z;static uint8_t asic[0x4000];
static int useint=0;static int badw=0,watch_lo,watch_hi;
static uint16_t sar[3],lp[3];static int lc[3];static uint8_t dcsr;static uint8_t vol[3];
static uint8_t rd(unsigned char*u,uint16_t a){
 if(a>=0xC000&&!(rmr&8)){int b=ub&31;uint8_t v=rom[blk*32+b][a&0x3fff];if(b==0&&(a&0x3fff)>=0x3ffd)blk=3-(a&3);return v;}
 if(a<0x4000&&!(rmr&4)){uint8_t v=rom[blk*32+(rmr2&7)][a];if(!(rmr2&7)&&a>=0x3ffd)blk=3-(a&3);return v;}
 if(a>=0x4000&&a<0x8000&&(rmr2&0x18)==0x18)return asic[a-0x4000];return ram[a];}
static void wr(unsigned char*u,uint16_t a,uint8_t v){
 if(a>=0x4000&&a<0x8000&&(rmr2&0x18)==0x18){asic[a-0x4000]=v;if(a>=0x6c00&&a<=0x6c0a){int c=(a-0x6c00)>>2,r=a&3;if(r==0)sar[c]=(sar[c]&0xff00)|(v&0xfe);if(r==1)sar[c]=(sar[c]&255)|v<<8;}if(a==0x6c0f)dcsr=v;return;}
 ram[a]=v;}
static int line,portc;static uint8_t keys[16];static uint8_t in(z80*q,uint8_t c){if(q->b==0xf4)return (portc>>6)==1?keys[portc&15]:255;return (q->b&0xb)==1?(line<16?0xff:0xfe):255;}
static void outp(z80*q,uint8_t c,uint8_t v){int p=q->b<<8|c;
 if(!(p&0x8000)&&(p&0x4000)){if((v&0xC0)==0x80){if(v&0x20)rmr2=v;else rmr=v;}}
 if(!(p&0x2000)&&(p&0x8000))ub=v;if((p>>8)==0xf6)portc=v;}
static void dma(){for(int c=0;c<3;c++)if(dcsr>>c&1){uint16_t w=ram[sar[c]]|ram[(uint16_t)(sar[c]+1)]<<8;sar[c]+=2;
 switch(w>>12){case 0:{int r=w>>8&15;if(r>=8&&r<=10)vol[r-8]=w&255;else{fprintf(stderr,"LOAD to R%d\n",r);exit(1);}}break;case 2:lc[c]=w&0xfff;lp[c]=sar[c];break;
  case 4:if(w&1){if(lc[c]){lc[c]--;sar[c]=lp[c];}}if(w&0x20)dcsr&=~(1<<c);break;default:fprintf(stderr,"bad DMA %04x at %04x ch%d lc %d line %02x%02x rep %02x%02x wr %02x%02x\n",w,sar[c],c,lc[c],ram[sar[c]-3],ram[sar[c]-4],ram[0xc00f],ram[0xc00e],0,0);exit(1);}}}

static FILE*VO;static uint8_t fb[216][768][3];static int vfrom,vto;
static void cpal(int x,uint8_t*p){p[0]=(asic[x]>>4)*17;p[1]=(asic[x+1]&15)*17;p[2]=(asic[x]&15)*17;}
static void vline(int line,long fr){ // display line 0 = scanline 72 (R7=30); picture 384x216 mode 1 pixels, 2 columns each
 static int ssa,sy;int y=line-72;uint8_t bd[3];cpal(0x2420,bd);int row=y+12;if(row<0||row>=216)return;
 for(int x=0;x<768;x++)memcpy(fb[row][x],bd,3);
 if(y>=0&&y<192){int split=asic[0x2801]+1;if(y==split)ssa=asic[0x2802]<<8|asic[0x2803];
  int base=y<split?0x1000:ssa,yy=y<split?y:y-split,ma=base+(yy/8)*32;uint8_t P[4][3];for(int i=0;i<4;i++)cpal(0x2400+2*i,P[i]);
  for(int i=0;i<32;i++){int ad=((ma+i)&0x3ff)*2+((ma+i)>>12&3)*0x4000+(yy%8)*0x800;for(int k=0;k<2;k++){int b=ram[ad+k];for(int p=0;p<4;p++){int c=(b>>(7-p)&1)|(b>>(3-p)&1)<<1;for(int h=0;h<2;h++)memcpy(fb[row][128+(i*2+k)*8+p*2+h],P[c],3);}}}
  for(int s=15;s>=0;s--){uint8_t*q=asic+0x2000+8*s;int X=q[0]|q[1]<<8,Y=q[2]|q[3]<<8,mx=q[4]>>2&3,my=q[4]&3;if(!mx||!my)continue;int j=y-Y;if(j<0||j>=16<<(my-1))continue;j>>=my-1;
   for(int i=0;i<16<<(mx-1);i++){int c=asic[s*256+j*16+(i>>(mx-1))]&15;if(c&&X+i<512)cpal(0x2420+2*c,fb[row][128+X+i]);}}}
 if(row==215&&fr>=vfrom&&fr<vto)fwrite(fb,1,sizeof fb,VO);}
int main(int n,char**v){FILE*f=fopen(v[1],"rb");static uint8_t d[1700000];int L=fread(d,1,sizeof d,f);fclose(f);int p=12;
 int cxpr=!memcmp(d+8,"CXME",4);
 while(p<L){int l=d[p+4]|d[p+5]<<8|d[p+6]<<16;int k=-1;if(!memcmp(d+p,"cb",2)||!memcmp(d+p,"CB",2))k=atoi((char[]){d[p+2],d[p+3],0});else if(!memcmp(d+p,"CX",2))k=d[p+2]<<8|d[p+3];
  if(k>=0&&k<96){memcpy(rom[k],d+p+8,l>16384?16384:l);if(k+1>nrom)nrom=k+1;}p+=8+l;}
 int t0=strtol(v[2],0,16),t1=strtol(v[3],0,16);int frames=atoi(v[4]);FILE*o=fopen(v[5],"wb"),*cs=fopen(v[6],"w");int irq=n>7?strtol(v[7],0,16):0;
 useint=n>8;z80_init(&z);z.read_byte=rd;z.write_byte=wr;z.port_in=in;z.port_out=outp;z.pc=0;z.sp=0xbff0;
 long nx=64,fr=0,st=0;long now=0;int started=0;
 for(int i=0;i<65536;i++)ram[i]=rand();
 VO=stdout;vfrom=atoi(getenv("VF"));vto=atoi(getenv("VT"));
 while(fr<frames){
  static int inup;static long free_;static int mdue;if(z.pc==t0&&ram[0x866F]>mdue){mdue=ram[0x866F];fprintf(stderr,"/*maxdue*/ due %d at frame %ld\n",mdue,fr);}if(z.pc==t0){st=now+1;inup=1;free_=0;}
  if(z.pc==t1&&st){fprintf(cs,"%ld\n",now+1-st+free_);st=0;inup=0;}
  unsigned long a=z.nop;int pc=z.pc;static int H[64],hi;static int lp0;if(abs(pc-lp0)>4)H[hi++&63]=lp0<<16|pc;lp0=pc;
  if(z.halted){now=nx;if(z.int_pending&&z.iff1)z80_step(&z);}else{z80_step(&z);unsigned long dn=z.nop-a;if(!dn&&!z.halted){fprintf(stderr,"no timing for opcode %02x %02x at %04x\n",rd(0,pc),rd(0,pc+1),pc);for(int q=40;q>0;q--)fprintf(stderr,"%04x ",H[(hi-q)&63]);exit(1);}if(irq&&st>=0&&inup)free_+=dn;else now+=dn;}
  while(now>=nx){nx+=64;line++;dma();if(started)vline(line,fr);if((dcsr&7)&&!started)fprintf(stderr,"DMA starts at line %d\n",line);if(dcsr&7){fwrite(vol,1,3,o);started=1;}
   if(line==312){line=0;if(started)fr++;static char*ks,*sh;static int once;if(!once){once=1;ks=getenv("KEYS");sh=getenv("SHOTS");}
    memset(keys,255,16);if(ks){char b[4000];strncpy(b,ks,3999);for(char*t=strtok(b,",");t;t=strtok(0,",")){int f,l,bi,ln;if(sscanf(t,"%d:%d:%d:%d",&f,&l,&bi,&ln)==4&&fr>=f&&fr<f+ln)keys[l]&=~(1<<bi);}}}
   /*AH*/if(line==96&&started&&!ram[0x8636]){static int mn=99;int a=(int8_t)(ram[0x8641]-ram[0x8632]);if(a<mn){mn=a;if(a<12)fprintf(stderr,"rows ready ahead of the marker: %d at frame %ld\n",a-1,fr);}}/*HA*/if(line==96){static char*sh;if(!sh){sh=getenv("SHOTS");if(!sh)sh="";}char b[4000];strncpy(b,sh,3999);static long last=-1;if(fr!=last)for(char*t=strtok(b,",");t;t=strtok(0,","))if(atol(t)==fr){char n[99];sprintf(n,"/tmp/shot_%ld.bin",fr);FILE*g=fopen(n,"wb");fwrite(ram,1,65536,g);fwrite(asic,1,16384,g);fclose(g);last=fr;}}
   if(0){}
   if(useint){if(line%52==2&&line<270)z80_gen_int(&z,0xff);}else if(!line)z.halted=0;}
 }
 if(n>9){FILE*g=fopen(v[9],"wb");fwrite(ram,1,65536,g);fclose(g);}fprintf(stderr,"done, blk %d, sp %04x\n",blk,z.sp);}
