#pragma once
#include "exp007_model.h"
#include <math.h>

namespace exp007 {
struct History {
  float rows[32][4]{};
  unsigned next = 0, count = 0;
  void reset() { next = count = 0; }
  void features(const float (&row)[4], float (&out)[40]) {
    for (unsigned c = 0; c < 4; ++c) out[c] = row[c];
    unsigned idx = 4;
    const unsigned columns[] = {2,3,0}, widths[] = {1,4,16,32};
    for (unsigned c : columns) {
      for (unsigned width : widths) {
        const unsigned n = count < width ? count : width;
        double sum = 0;
        float lo = row[c], hi = row[c];
        for (unsigned j = 0; j < n; ++j) {
          const float v = rows[(next + 31 - j) % 32][c];
          if (!j || v < lo) lo = v;
          if (!j || v > hi) hi = v;
          sum += v;
        }
        out[idx++] = row[c] - lo;
        out[idx++] = row[c] - hi;
        out[idx++] = n ? row[c] - sum/n : 0;
      }
    }
    for (unsigned c = 0; c < 4; ++c) rows[next][c] = row[c];
    next = (next + 1) % 32;
    if (count < 32) ++count;
  }
};
inline bool decision(const float (&x)[40]) {
  double score = bias;
  for (unsigned i : roots) {
    while (nodes[i].f != 255)
      i += x[nodes[i].f] <= nodes[i].v ? 1 : nodes[i].right;
    score += nodes[i].v;
  }
  return score >= 0;
}
}
