#include "model_data.h"
#include <cstdio>
#include <chrono>
int main(){
 float v,i,p,t;int target,count=0;
 double sum=0,sq=0;
 while(scanf("%f%f%f%f%d",&v,&i,&p,&t,&target)==5){
 auto start=std::chrono::steady_clock::now();
 int result=wattmind::predict(v,i,p,t);
 auto elapsed=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
 if(result!=target) return 2;
 count++;sum+=elapsed;sq+=elapsed*elapsed;
 }
 if(count<100)return 1;
 printf("S3 host C++ %d matches, mean/std ms %.7f %.7f, data bytes %zu\n",count,sum/count,sqrt((sq-sum*sum/count)/(count-1)),sizeof(wattmind::nodes)+sizeof(wattmind::roots));}
