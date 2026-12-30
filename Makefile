CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Wpedantic

memviz: src/main.c src/heap.c src/heap.h
	$(CC) $(CFLAGS) src/main.c src/heap.c -o $@

test_heap: tests/test_heap.c src/heap.c src/heap.h
	$(CC) $(CFLAGS) -Isrc tests/test_heap.c src/heap.c -o $@

.PHONY: test clean
test: memviz test_heap
	./test_heap
	./memviz -s < examples/holes.txt | diff -u tests/holes.out -
	./memviz < examples/merge.txt > /dev/null

clean:
	rm -f memviz test_heap
