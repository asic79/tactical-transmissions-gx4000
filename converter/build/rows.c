#include "play.h"
int main(int n,char**v){load(v[1]);FILE*o=fopen(v[2],"wb");while(1){int r[2]={pos,row};int dl=pdt2;if(!tick())break;if(cnt||dl)r[1]=-1;fwrite(r,4,2,o);}}
