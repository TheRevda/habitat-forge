#include "erosion.hpp"
#include <iostream>
#include <numeric>
void check(bool ok, const char *name) {
  if (!ok)
    throw std::runtime_error(name);
}
int main() {
  try {
    std::vector<double> flat(81, 7);
    habitat::erode(flat, 9, 30, 2, .3);
    check(flat == std::vector<double>(81, 7), "flat terrain changes");
    std::vector<double> hill(81, 0);
    hill[40] = 50;
    auto copy = hill;
    habitat::erode(hill, 9, 100, 2, .12);
    habitat::erode(copy, 9, 100, 2, .12);
    check(hill == copy, "nondeterministic transport");
    check(hill[40] < 50, "peak does not slump");
    check(std::abs(std::accumulate(hill.begin(), hill.end(), 0.0) - 50) < 1e-10,
          "mass not conserved");
    check(*std::min_element(hill.begin(), hill.end()) >= 0, "negative height");
    bool rejected = false;
    try {
      hill[0] = NAN;
      habitat::erode(hill, 9, 1, 2, .2);
    } catch (const std::invalid_argument &) {
      rejected = true;
    }
    check(rejected, "NaN accepted");
    rejected = false;
    try {
      habitat::erode(flat, 9, 1, 0, .2);
    } catch (const std::invalid_argument &) {
      rejected = true;
    }
    check(rejected, "zero spacing accepted");
    std::cout << "PASS 7 erosion contracts\n";
    return 0;
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
}
