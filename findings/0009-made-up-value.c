#include <stdio.h>

__attribute__((noinline)) static void checkpoint(long value) {
    printf("checkpoint %ld\n", value);
}

__attribute__((noinline)) static long work(long a, long b) {
    double half = (double)a / 2;
    long rest = a % 5;
    checkpoint(b);
    return b + 1;
}

int main(int argc, char **argv) {
    printf("result %ld\n", work(argc + 26, argc + 37));
}
