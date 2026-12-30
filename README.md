# Memory Allocator Visualizer

I wrote a small heap allocator in C to compare first fit, best fit and worst fit. The heap is 512 bytes so I can print the whole thing on one line, 8 bytes per character.

```sh
make
./memviz < examples/holes.txt
```

Watch where each allocator puts `E`. Only best fit leaves room for both `F` and `G` in this example.

The PySide6 GUI calls the same C code through `ctypes`. It uses GCC to build the shared library on startup.

```sh
python3 -m pip install PySide6
python3 gui.py
```


I implemented the allocation algorithms, block splitting and coalescing in C. For the GUI, I used Python and PySide6, calling the C functions directly through ctypes. This was also a good opportunity to work with pointers, memory alignment and shared libraries.
