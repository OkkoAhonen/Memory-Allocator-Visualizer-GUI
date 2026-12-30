#include "heap.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct run {
    const char *name;
    struct heap heap;
    unsigned char *ptr[26];
};

static void display(const struct run *run, const char *result)
{
    const struct heap *h = &run->heap;
    char map[UNITS + 1];
    memset(map, '.', UNITS);
    map[UNITS] = '\0';
    for (int id = 0; id < 26; id++) {
        if (run->ptr[id]) {
            size_t start = (size_t)(run->ptr[id] - h->data) / UNIT;
            memset(map + start, 'A' + id, h->blocks[start].units);
        }
    }
    printf("%-6s |%s| %s\n", run->name, map, result);
}

static const char *apply(struct run *run, int id, size_t bytes)
{
    if (bytes) {
        run->ptr[id] = heap_alloc(&run->heap, bytes);
        return run->ptr[id] ? "ok" : "fail";
    }
    if (!run->ptr[id])
        return "skip";
    heap_free(&run->heap, run->ptr[id]);
    run->ptr[id] = NULL;
    return "ok";
}


static bool parse(char *line, bool active[], int *id, size_t *bytes)
{
    char *op = strtok(line, " \t\r\n");
    char *key = strtok(NULL, " \t\r\n");
    char *arg = strtok(NULL, " \t\r\n");
    if (!op || !key || key[1] || key[0] < 'A' || key[0] > 'Z')
        return false;

    *id = key[0] - 'A';
    if (strcmp(op, "free") == 0 && !arg && active[*id]) {
        *bytes = 0;
        active[*id] = false;
        return true;
    }
    if (strcmp(op, "alloc") != 0 || !arg || active[*id] ||
        strtok(NULL, " \t\r\n") || strspn(arg, "0123456789") != strlen(arg))
        return false;

    unsigned long n = strtoul(arg, NULL, 10);
    if (!n || n > CAPACITY)
        return false;
    *bytes = n;
    active[*id] = true;
    return true;
}

int main(int argc, char **argv)
{
    bool summary = argc == 2 && strcmp(argv[1], "-s") == 0;
    if (argc > 1 && !summary) {
        fprintf(stderr, "Usage: %s [-s] < trace.txt\n", argv[0]);
        return 1;
    }

    struct run runs[] = {
        [FIRST_FIT] = { .name = "first" },
        [BEST_FIT]  = { .name = "best" },
        [WORST_FIT] = { .name = "worst" }
    };
    for (int i = 0; i < 3; i++)
        heap_init(&runs[i].heap, i);

    if (!summary)
        printf("%d bytes, %d bytes per cell, . = free\n", CAPACITY, UNIT);
    bool active[26] = { false };
    char line[128];
    size_t number = 0;
    while (fgets(line, sizeof line, stdin)) {
        number++;
        int id;
        size_t bytes;
        if ((!strchr(line, '\n') && !feof(stdin)) ||
            !parse(line, active, &id, &bytes)) {
            fprintf(stderr, "Invalid command or ID on line %zu\n", number);
            return 1;
        }
        if (!summary) {
            if (bytes)
                printf("\n%zu. alloc %c %zu\n", number, 'A' + id, bytes);
            else
                printf("\n%zu. free %c\n", number, 'A' + id);
        }
        for (int i = 0; i < 3; i++) {
            const char *result = apply(&runs[i], id, bytes);
            if (!summary)
                display(&runs[i], result);
        }
        fflush(stdout);
    }
    if (ferror(stdin)) {
        perror("stdin");
        return 1;
    }

    puts("\npolicy    requests    failed    probes/request    final frag.");
    for (int i = 0; i < 3; i++) {
        const struct heap *h = &runs[i].heap;
        double avg = h->requests ? (double)h->probes / h->requests : 0;
        printf("%-6s %11zu %9zu %17.2f %12.1f%%\n", runs[i].name,
               h->requests, h->failures, avg, fragmentation(h));
    }
    return 0;
}
