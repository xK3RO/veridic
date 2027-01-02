#include <stdio.h>
__attribute__((noinline)) void checkpoint(long v) { printf("checkpoint %ld\n", v); }
__attribute__((noinline)) long twice(long v) { return v * 2; }
__attribute__((noinline)) long work(long a, long b) {
  long w = a;
  if (b > 3)
    w = twice(b);
  long x = a - 5;
  checkpoint(b);
  return w - b;
}
int main(int argc, char **argv) { printf("result %ld\n", work(argc + 38, 10)); }
