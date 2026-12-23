#include "old.h"
#include <cstdio>
int main(){float v,i,p,t;while(scanf("%f%f%f%f",&v,&i,&p,&t)==4) printf("%d\n",wattmind::predict(v,i,p,t));}