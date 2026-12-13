#pragma once
#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <utility>
#include <vector>
namespace habitat {
// Simultaneous four-neighbour thermal transport; closed, no-flux boundaries.
inline void erode(std::vector<double> &h, int n, int rounds, double spacing,
                  double repose) {
  if (n < 3 || n > 1025 || h.size() != size_t(n) * n || rounds < 0 ||
      rounds > 2000 || !std::isfinite(spacing) || spacing <= 0 ||
      !std::isfinite(repose) || repose < 0)
    throw std::invalid_argument("invalid erosion parameters");
  for (double v : h)
    if (!std::isfinite(v) || v < 0)
      throw std::invalid_argument("height must be finite and nonnegative");
  std::vector<double> delta(h.size());
  for (int step = 0; step < rounds; ++step) {
    std::fill(delta.begin(), delta.end(), 0.0);
    for (int y = 0; y < n; ++y)
      for (int x = 0; x < n; ++x) {
        int i = y * n + x;
        for (auto d : {std::pair<int, int>{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
          int nx = x + d.first, ny = y + d.second;
          if (nx < 0 || ny < 0 || nx >= n || ny >= n)
            continue;
          int j = ny * n + nx;
          double excess = h[i] - h[j] - spacing * repose;
          if (excess > 0) {
            double flow = excess * .20;
            delta[i] -= flow;
            delta[j] += flow;
          }
        }
      }
    for (size_t i = 0; i < h.size(); ++i)
      h[i] += delta[i];
  }
}
} // namespace habitat
