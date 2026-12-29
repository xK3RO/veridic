#include <stdio.h>

__attribute__((noinline)) void update(long *x, long y) {
  *x += y;
}

__attribute__((noinline)) void checkpoint(void) {
  puts("checkpoint");
}

__attribute__((noinline)) long work(long a, long b) {
  long u = a;
  update(&u, b);
  if (a < b) {
    u = a * 7;
  }
  checkpoint();
  return u;
}

int main(int argc, char **argv) {
  printf("result %ld\n", work(argc, 99));
}
