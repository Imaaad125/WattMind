#include "inference.h"
#include <iomanip>
#include <iostream>

int main() {
    float features[17];
    std::cout << std::setprecision(17);
    while (std::cin >> features[0]) {
        for (int j = 1; j < 17; ++j)
            if (!(std::cin >> features[j])) return 2;
        std::cout << anomaly_score(features) << '\n';
    }
}
