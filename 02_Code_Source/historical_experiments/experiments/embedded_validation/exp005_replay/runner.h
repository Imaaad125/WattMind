#pragma once
#include <cmath>
#include <cstdio>
#include "features.h"
#include "fixture.h"
#include "inference.h"
template<class Clock> void replay(Clock now, bool timed) {
    History history;
    double max_error=0, mean=0, m2=0;
    int py_diff=0, cpp_diff=0, feature_diff=0, n=0;
    for(const Sample &s:samples) {
        float x[13]; history.decode(s.home,s.session,s.raw,x);
        for(int j=0;j<13;j++) {
            double error=std::fabs(double(x[j])-s.ref[j]);
            max_error=std::max(max_error,error);
            feature_diff+=error>0.0005;
        }
        if(!n) for(int k=0;k<32;k++) {volatile bool warm=detect_anomaly(x); (void)warm;}
        auto start=now();
        volatile bool decision=detect_anomaly(x);
        auto elapsed=now()-start;
        n++; py_diff+=decision!=s.python; cpp_diff+=decision!=s.cpp;
        double delta=elapsed-mean; mean+=delta/n; m2+=delta*(elapsed-mean);
        if(timed) std::printf("ROW,%d,%d,%d,%d,%lld\n",n,s.home,s.session,int(decision),(long long)elapsed);
    }
    std::printf("rows=%d feature_values=%d max_abs_error=%.9g above_tolerance=%d python_diff=%d cpp_diff=%d\n",n,n*13,max_error,feature_diff,py_diff,cpp_diff);
    if(timed) std::printf("inference_us mean=%.4f sample_sd=%.4f\n",mean,std::sqrt(m2/(n-1)));
}
