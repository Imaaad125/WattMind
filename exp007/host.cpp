#include "exp007.h"
#include <cstdio>
struct Result {float features[40]; int prediction;};
int main(){
  exp007::History history;
  float row[4];
  int reset;
  while(scanf("%d %f %f %f %f",&reset,&row[0],&row[1],&row[2],&row[3])==5){
    if(reset) history.reset();
    Result r{};
    history.features(row,r.features);
    r.prediction=exp007::decision(r.features);
    if(fwrite(&r,sizeof(r),1,stdout)!=1)return 1;
  }
}
