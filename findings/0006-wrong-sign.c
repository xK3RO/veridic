#include <stdio.h>
__attribute__((noinline)) void checkpoint(long v) { printf("%ld\n", v); }
__attribute__((noinline)) long work(long a, long b) {
  long x = a - 8;
  checkpoint(b);
  return b - x;
}
int main(int argc, char **argv) { return (int)work(argc + 10, 13); }
