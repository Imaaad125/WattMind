#pragma once
#include "model.h"
#include <algorithm>
#include <cstring>

inline double anomaly_score(const float *features) {
    double score = 0;
    unsigned start = 0;
    for (unsigned end : ends) {
        unsigned sum = 0;
        for (unsigned k = start; k < end; ++k) {
            unsigned i = roots[k];
            while (nodes[i].f != 255) {
                float threshold;
                std::memcpy(&threshold, &nodes[i].v, sizeof threshold);
                i += features[nodes[i].f] <= threshold ? 1 : nodes[i].right;
            }
            sum += nodes[i].v;
        }
        score = std::max(score, double(sum) / ((end - start) * 65535));
        start = end;
    }
    return score;
}

inline bool detect_anomaly(const float *features) {
    return anomaly_score(features) >= cutoff;
}
