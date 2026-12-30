#pragma once
#include <algorithm>
#include <cstddef>
struct History {
    float past[3][30]{};
    int used=0, next=0, home=-1, session=-1;
    void decode(int h, int s, const float *raw, float *x) {
        if(h!=home || s!=session) { used=next=0; home=h; session=s; }
        std::copy(raw,raw+4,x);
        const int source[]={2,3,0}, windows[]={1,5,30};
        int f=4;
        for(int k=0;k<3;k++) {
            for(int w:windows) {
                int n=std::min(used,w);
                double sum=0;
                for(int j=1;j<=n;j++) sum+=past[k][(next+30-j)%30];
                x[f++]=n ? raw[source[k]]-sum/n : 0;
            }
            past[k][next]=raw[source[k]];
        }
        used=std::min(30,used+1); next=(next+1)%30;
    }
};
