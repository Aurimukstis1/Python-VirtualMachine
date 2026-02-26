class Process:
    def __init__(self, pid):
        self.pid = pid
        self.page_table = {}
        self.exit_code = 0
        self.registers = {
            "r0":0,
            "r1":0,
            "r2":0,
            "r3":0,
            "r4":0,
            "r5":0,
            "r6":0,
            "r7":0,
            "sp":0,
            "fp":0,
            "pc":0,
            "fz":0,
            "fc":0,
            "fn":0,
            "fo":0,
            "c0":0xFF, 
            "b0":0x01
        }