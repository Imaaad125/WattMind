#include "../../edge/model_data.h"
#include <cstdio>
int main() {
    std::printf("Host ABI only: Node=%zu B; nodes=%zu B; roots=%zu B\n",
        sizeof(wattmind::Node),sizeof(wattmind::nodes),sizeof(wattmind::roots));
}
