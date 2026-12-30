#include "heap.h"

void heap_init(struct heap *h, enum policy policy)
{
    *h = (struct heap){ .policy = policy };
    h->blocks[0].units = UNITS;
}

static size_t find_block(struct heap *h, size_t need)
{
    size_t choice = UNITS;
    for (size_t i = 0; i < UNITS; i += h->blocks[i].units) {
        struct block b = h->blocks[i];
        h->probes++;
        if (b.used || b.units < need)
            continue;
        if (h->policy == FIRST_FIT)
            return i;
        if (h->policy == BEST_FIT && b.units == need)
            return i;

        if (choice == UNITS ||
            (h->policy == BEST_FIT && b.units < h->blocks[choice].units) ||
            (h->policy == WORST_FIT && b.units > h->blocks[choice].units))
            choice = i;
    }
    return choice;
}

void *heap_alloc(struct heap *h, size_t bytes)
{
    h->requests++;
    if (bytes == 0 || bytes > CAPACITY) {
        h->failures++;
        return NULL;
    }

    size_t need = (bytes + UNIT - 1) / UNIT;
    size_t i = find_block(h, need);
    if (i == UNITS) {
        h->failures++;
        return NULL;
    }

    size_t rest = h->blocks[i].units - need;
    if (rest)
        h->blocks[i + need] = (struct block){ .units = rest };
    h->blocks[i] = (struct block){ .units = need, .used = true };
    return &h->data[i * UNIT];
}

bool heap_free(struct heap *h, void *ptr)
{
    size_t prev = UNITS;
    for (size_t i = 0; i < UNITS; i += h->blocks[i].units) {
        struct block *b = &h->blocks[i];
        if (ptr != &h->data[i * UNIT]) {
            prev = i;
            continue;
        }
        if (!b->used)
            return false;

        b->used = false;
        size_t next = i + b->units;
        if (next < UNITS && !h->blocks[next].used)
            b->units += h->blocks[next].units;
        if (prev != UNITS && !h->blocks[prev].used)
            h->blocks[prev].units += b->units;
        return true;
    }
    return false;
}

double fragmentation(const struct heap *h)
{
    size_t total = 0, largest = 0;
    for (size_t i = 0; i < UNITS; i += h->blocks[i].units) {
        struct block b = h->blocks[i];
        if (!b.used) {
            total += b.units;
            if (b.units > largest)
                largest = b.units;
        }
    }
    return total ? 100.0 * (total - largest) / total : 0.0;
}
