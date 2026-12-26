#include <stdio.h>
__attribute__((noinline)) void checkpoint(long v) { printf("%ld\n", v); }
__attribute__((noinline)) double work(long a) {
  long s = a * 3;
  asm volatile("" ::: "rbx", "rbp", "r12", "r13", "r14", "r15");
  checkpoint(a);
  double d = s / 4.0;
  checkpoint(a);
  return d + 1;
}
int main(int argc, char **argv) { return work(argc + 11) == 3; }
