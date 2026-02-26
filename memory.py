import struct

class MemoryManagementUnit:
    FRAME_SIZE = 0x1000  # 4 KiB

    def __init__(self, memory_amount:int = 256*FRAME_SIZE):
        self.num_frames = memory_amount // self.FRAME_SIZE
        self.frames = [bytearray(self.FRAME_SIZE) for _ in range(self.num_frames)]
        self.free_frames = set(range(self.num_frames))

        print(f"{memory_amount} bytes of memory")
        print(f"{self.num_frames} frames of {self.FRAME_SIZE} bytes")

    # -------------------------
    #* Physical memory access
    # -------------------------

    def read_physical(self, frame, offset):
        return self.frames[frame][offset]

    def write_physical(self, frame, offset, value):
        self.frames[frame][offset] = value

    # -------------------------
    #* Frame allocation
    # -------------------------

    def allocate_frame(self):
        if not self.free_frames:
            raise Exception("MMU out of free physical memory!")
        return self.free_frames.pop()

    def free_frame(self, frame):
        self.free_frames.add(frame)

    # -------------------------
    #* Virtual memory functions
    # -------------------------

    def translate(self, process, virtual_address):
        page = virtual_address // self.FRAME_SIZE
        offset = virtual_address % self.FRAME_SIZE

        if page not in process.page_table:
            self.handle_page_fault(process, page)

        frame = process.page_table[page]
        return frame, offset

    def handle_page_fault(self, process, page):
        frame = self.allocate_frame()
        self.frames[frame][:] = bytes(self.FRAME_SIZE)
        process.page_table[page] = frame

    def read(self, process, virtual_address):
        frame, offset = self.translate(process, virtual_address)
        return self.read_physical(frame, offset)

    def write(self, process, virtual_address, value):
        frame, offset = self.translate(process, virtual_address)
        self.write_physical(frame, offset, value)

    def write_int(self, process, addr, value, size, signed):
        data = value.to_bytes(size, "little", signed=signed)
        for i, b in enumerate(data):
            self.write(process, addr + i, b)

    def read_int(self, process, addr, size, signed):
        data = bytes(self.read(process, addr + i) for i in range(size))
        return int.from_bytes(data, "little", signed=signed)

    """
    # 1 byte
    read_uint8 / write_uint8
    read_int8  / write_int8
    """

    def write_uint8(self, process, addr, value):
        self.write_int(process, addr, value, 1, signed=False)

    def read_uint8(self, process, addr):
        return self.read_int(process, addr, 1, signed=False)
    
    def write_int8(self, process, addr, value):
        self.write_int(process, addr, value, 1, signed=True)

    def read_int8(self, process, addr):
        return self.read_int(process, addr, 1, signed=True)
    
    """
    # 2 bytes
    read_uint16 / write_uint16
    read_int16  / write_int16
    """

    def write_uint16(self, process, addr, value):
        self.write_int(process, addr, value, 2, signed=False)

    def read_uint16(self, process, addr):
        return self.read_int(process, addr, 2, signed=False)
    
    def write_int16(self, process, addr, value):
        self.write_int(process, addr, value, 2, signed=True)

    def read_int16(self, process, addr):
        return self.read_int(process, addr, 2, signed=True)

    """
    # 4 bytes
    read_uint32 / write_uint32
    read_int32  / write_int32
    """

    def write_uint32(self, process, addr, value):
        self.write_int(process, addr, value, 4, signed=False)

    def read_uint32(self, process, addr):
        return self.read_int(process, addr, 4, signed=False)
    
    def write_int32(self, process, addr, value):
        self.write_int(process, addr, value, 4, signed=True)

    def read_int32(self, process, addr):
        return self.read_int(process, addr, 4, signed=True)

    """
    # 8 bytes
    read_uint64 / write_uint64
    read_int64  / write_int64
    """

    def write_uint64(self, process, addr, value):
        self.write_int(process, addr, value, 8, signed=False)

    def read_uint64(self, process, addr):
        return self.read_int(process, addr, 8, signed=False)
    
    def write_int64(self, process, addr, value):
        self.write_int(process, addr, value, 8, signed=True)

    def read_int64(self, process, addr):
        return self.read_int(process, addr, 8, signed=True)
    
    """
    FLOATS
    # 4 bytes
    read_float32 / write_float32
    """

    def write_float32(self, process, addr, value):
        data = struct.pack("<f", value)
        for i, b in enumerate(data):
            self.write(process, addr + i, b)

    def read_float32(self, process, addr):
        data = bytes(self.read(process, addr + i) for i in range(4))
        return struct.unpack("<f", data)[0]
    
    """
    # 8 bytes
    read_float64 / write_float64
    """

    def write_float64(self, process, addr, value):
        data = struct.pack("<d", value)
        for i, b in enumerate(data):
            self.write(process, addr + i, b)

    def read_float64(self, process, addr):
        data = bytes(self.read(process, addr + i) for i in range(8))
        return struct.unpack("<d", data)[0]
