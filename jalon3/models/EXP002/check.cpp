#include "model_data.h"
#include <cstdio>
int main(){
  using namespace wattmind;
  fprintf(stderr,"Host array bytes %zu\n",sizeof(nodes)+sizeof(roots));
  float v,i,p,t;
  while(scanf("%f%f%f%f",&v,&i,&p,&t)==4) printf("%d\n",predict(v,i,p,t));
}