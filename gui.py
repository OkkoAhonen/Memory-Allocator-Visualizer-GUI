import ctypes
import string
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QSpinBox,
    QComboBox, QVBoxLayout, QHBoxLayout
)


UNIT_SIZE = 8
UNIT_COUNT = 64
HEAP_SIZE = UNIT_SIZE * UNIT_COUNT

POLICIES = ["First fit", "Best fit", "Worst fit"]
COLORS = ["#32669b", "#147666", "#96502b", "#79568f", "#a33e60"]


# Samat tietorakenteet kuin heap.h:ssa
class Block(ctypes.Structure):
    _fields_ = [
        ("units", ctypes.c_size_t),
        ("used", ctypes.c_bool)
    ]


class Heap(ctypes.Structure):
    _fields_ = [
        ("data", ctypes.c_ubyte * HEAP_SIZE),
        ("blocks", Block * UNIT_COUNT),
        ("policy", ctypes.c_int),
        ("requests", ctypes.c_size_t),
        ("failures", ctypes.c_size_t),
        ("probes", ctypes.c_size_t)
    ]


def load_heap(folder):
    source = Path(__file__).resolve().parent / "src" / "heap.c"
    library = Path(folder) / "heap.so"

    subprocess.run([
        "gcc", "-std=c11", "-shared", "-fPIC",
        str(source), "-o", str(library)
    ], check=True)

    lib = ctypes.CDLL(str(library))
    heap_ptr = ctypes.POINTER(Heap)

    lib.heap_init.argtypes = [heap_ptr, ctypes.c_int]
    lib.heap_init.restype = None

    lib.heap_alloc.argtypes = [heap_ptr, ctypes.c_size_t]
    lib.heap_alloc.restype = ctypes.c_void_p

    lib.heap_free.argtypes = [heap_ptr, ctypes.c_void_p]
    lib.heap_free.restype = ctypes.c_bool

    lib.fragmentation.argtypes = [heap_ptr]
    lib.fragmentation.restype = ctypes.c_double

    return lib


class MemoryBar(QWidget):
    def __init__(self):
        super().__init__()

        self.heap = Heap()
        self.allocations = {}
        self.setFixedHeight(34)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#e1e6eb"))
        painter.setPen(Qt.GlobalColor.white)

        base_address = ctypes.addressof(self.heap.data)
        width = self.width()
        height = self.height()

        for letter, address in self.allocations.items():
            if not address:
                continue

            # Lasketaan lohkon sijainti muistialueen alusta
            index = (address - base_address) // UNIT_SIZE
            units = self.heap.blocks[index].units

            x = index * width // UNIT_COUNT
            end = (index + units) * width // UNIT_COUNT
            block_width = end - x

            color_index = ord(letter) - ord("A")
            color = QColor(COLORS[color_index % len(COLORS)])

            painter.fillRect(x, 0, block_width - 1, height, color)
            painter.drawText(
                x, 0, block_width, height,
                Qt.AlignmentFlag.AlignCenter, letter
            )

        painter.end()


class Window(QWidget):
    def __init__(self, lib):
        super().__init__()

        self.lib = lib
        self.bars = []
        self.stats = []
        self.next_id = 0

        self.setWindowTitle("Memory Allocator Visualizer")
        self.setMinimumWidth(800)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        controls = QHBoxLayout()

        self.size_box = QSpinBox()
        self.size_box.setRange(1, HEAP_SIZE)
        self.size_box.setValue(64)
        self.size_box.setSuffix(" B")

        self.alloc_button = QPushButton("Allocate")
        self.free_button = QPushButton("Free")
        self.reset_button = QPushButton("Reset")

        self.ids = QComboBox()
        self.ids.setMinimumWidth(115)

        controls.addWidget(self.size_box)
        controls.addWidget(self.alloc_button)
        controls.addWidget(self.ids)
        controls.addWidget(self.free_button)
        controls.addStretch()
        controls.addWidget(self.reset_button)

        layout.addLayout(controls)

        info = QLabel(
            f"{HEAP_SIZE} bytes per heap   ·   Grey = free   ·   "
            f"{UNIT_SIZE} bytes per unit"
        )
        layout.addWidget(info)

        for name in POLICIES:
            header = QHBoxLayout()

            title = QLabel(f"<b>{name}</b>")
            stats = QLabel()
            bar = MemoryBar()

            header.addWidget(title)
            header.addStretch()
            header.addWidget(stats)

            layout.addLayout(header)
            layout.addWidget(bar)

            self.bars.append(bar)
            self.stats.append(stats)

        self.status = QLabel()
        layout.addWidget(self.status)

        self.alloc_button.clicked.connect(self.allocate)
        self.free_button.clicked.connect(self.release)
        self.reset_button.clicked.connect(self.reset)

        self.reset()

    def reset(self):
        for i, bar in enumerate(self.bars):
            self.lib.heap_init(bar.heap, i)
            bar.allocations.clear()

        self.ids.clear()
        self.next_id = 0

        self.status.setText("Ready")
        self.update_stats()

    def get_next_letter(self):
        letters = string.ascii_uppercase

        for _ in range(len(letters)):
            letter = letters[self.next_id]
            self.next_id = (self.next_id + 1) % len(letters)

            if self.ids.findData(letter) == -1:
                return letter

        return None

    def allocate(self):
        letter = self.get_next_letter()

        if letter is None:
            return

        size = self.size_box.value()
        failed = []

        for i, bar in enumerate(self.bars):
            address = self.lib.heap_alloc(bar.heap, size)
            bar.allocations[letter] = address

            if not address:
                failed.append(POLICIES[i])

        self.ids.addItem(f"{letter}  ({size} B)", letter)
        self.ids.setCurrentIndex(self.ids.count() - 1)

        if failed:
            result = "Failed on " + ", ".join(failed)
        else:
            result = "OK"

        self.status.setText(f"alloc {letter} {size}   ·   {result}")
        self.update_stats()

    def release(self):
        letter = self.ids.currentData()

        if letter is None:
            return

        for bar in self.bars:
            address = bar.allocations.pop(letter, None)

            # Varaus on voinut epäonnistua jollakin algoritmilla
            if address:
                self.lib.heap_free(bar.heap, address)

        self.ids.removeItem(self.ids.currentIndex())

        self.status.setText(f"free {letter}")
        self.update_stats()

    def update_stats(self):
        self.free_button.setEnabled(self.ids.count() > 0)
        self.alloc_button.setEnabled(self.ids.count() < 26)

        for i, bar in enumerate(self.bars):
            heap = bar.heap

            if heap.requests > 0:
                average = heap.probes / heap.requests
            else:
                average = 0

            fragmentation = self.lib.fragmentation(heap)

            self.stats[i].setText(
                f"{heap.requests} requests     "
                f"{heap.failures} failed     "
                f"{average:.2f} probes/request     "
                f"{fragmentation:.1f}% fragmentation"
            )

            bar.update()


if __name__ == "__main__":
    if sys.platform != "linux":
        sys.exit("This program requires Linux.")

    if ctypes.sizeof(ctypes.c_void_p) != 8:
        sys.exit("64-bit Python is required.")

    app = QApplication(sys.argv)

    with tempfile.TemporaryDirectory() as folder:
        lib = load_heap(folder)
        window = Window(lib)
        window.show()

        sys.exit(app.exec())