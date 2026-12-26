#include <stdio.h>
__attribute__((noinline)) void checkpoint(long v) { printf("%ld\n", v); }
__attribute__((noinline)) long work(long a, long b) {
  int less = a < b;
  int more = a > b;
  checkpoint(a);
  return a ^ b;
}
int main(int argc, char **argv) { return work(argc - 5, argc + 36) == 3; }
