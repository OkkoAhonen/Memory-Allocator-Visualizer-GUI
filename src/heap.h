#ifndef HEAP_H
#define HEAP_H

#include <stdbool.h>
#include <stddef.h>

enum { UNIT = 8, UNITS = 64, CAPACITY = UNIT * UNITS };
enum policy { FIRST_FIT, BEST_FIT, WORST_FIT };

struct block {
    size_t units;
    bool used;
};

struct heap {
    _Alignas(UNIT) unsigned char data[CAPACITY];
    /* Only the first slot of each block holds a valid descriptor. */
    struct block blocks[UNITS];
    enum policy policy;
    size_t requests, failures, probes;
};

void heap_init(struct heap *h, enum policy policy);
void *heap_alloc(struct heap *h, size_t bytes);
bool heap_free(struct heap *h, void *ptr);
double fragmentation(const struct heap *h);

#endif
