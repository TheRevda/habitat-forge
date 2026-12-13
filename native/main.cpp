#include "erosion.hpp"
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <numeric>
#include <string>

namespace {
int integer(const char *text) {
  size_t used = 0;
  int value = std::stoi(text, &used);
  if (used != std::string(text).size())
    throw std::invalid_argument("invalid integer argument");
  return value;
}
double number(const char *text) {
  size_t used = 0;
  double value = std::stod(text, &used);
  if (used != std::string(text).size())
    throw std::invalid_argument("invalid numeric argument");
  return value;
}
} // namespace

int main(int argc, char **argv) {
  try {
    if (argc != 8)
      throw std::invalid_argument(
          "usage: habitat_erosion input.f32 output.f32 grid rounds spacing_m "
          "repose output_stats.json");
    if (std::filesystem::exists(argv[2]) || std::filesystem::exists(argv[7]))
      throw std::invalid_argument("output already exists");
    if (std::filesystem::weakly_canonical(argv[2]) ==
        std::filesystem::weakly_canonical(argv[7]))
      throw std::invalid_argument("height and statistics outputs must differ");
    uint32_t endian = 1;
    if (*reinterpret_cast<unsigned char *>(&endian) != 1 ||
        sizeof(float) != 4 || !std::numeric_limits<float>::is_iec559)
      throw std::runtime_error("little-endian IEEE float host required");
    int n = integer(argv[3]), rounds = integer(argv[4]);
    if (n < 3 || n > 1025)
      throw std::invalid_argument("grid out of range");
    std::vector<float> raw(size_t(n) * n);
    std::ifstream in(argv[1], std::ios::binary);
    in.read(reinterpret_cast<char *>(raw.data()), raw.size() * 4);
    if (!in || in.peek() != EOF)
      throw std::runtime_error("input byte count differs from grid");
    std::vector<double> h(raw.begin(), raw.end());
    double before = std::accumulate(h.begin(), h.end(), 0.0);
    habitat::erode(h, n, rounds, number(argv[5]), number(argv[6]));
    for (size_t i = 0; i < h.size(); ++i)
      raw[i] = static_cast<float>(h[i]);
    double after = std::accumulate(raw.begin(), raw.end(), 0.0);
    std::ofstream out(argv[2], std::ios::binary);
    out.write(reinterpret_cast<const char *>(raw.data()), raw.size() * 4);
    if (!out)
      throw std::runtime_error("output write failed");
    std::ofstream stats(argv[7]);
    stats.precision(17);
    stats << "{\"mass_before\":" << before
          << ",\"mass_after_float32\":" << after << ",\"rounds\":" << rounds
          << "}\n";
    if (!stats)
      throw std::runtime_error("stats write failed");
    return 0;
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
}
