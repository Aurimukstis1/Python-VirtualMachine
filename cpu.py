class CPU:
    KERNEL  = 0x00
    USER    = 0x01
    MASK    = 0xFFFFFFFF
    MSB     = 0x80000000

    def __init__(self, mmu):
        self.MMU = mmu
        self.mode = self.KERNEL
        self.registers = {
            # general purpose
            "r0": 0, # register 1
            "r1": 0, # register 2
            "r2": 0, # register 3
            "r3": 0, # register 4
            "r4": 0, # register 5
            "r5": 0, # register 6
            "r6": 0, # register 7
            "r7": 0, # register 8
            # reserved
            "sp": 0, # stack pointer
            "fp": 0, # frame pointer
            "pc": 0, # program counter
            "l0": 0, # loop counter
            "i0": 0, # index counter
            "b0": 1, # bytesize write/read
            # flags
            "fz": 0, # flag [zero]
            "fc": 0, # flag [carry]
            "fn": 0, # flag [negative]
            "fo": 0, # flag [overflow]
            # codes
            "c0": 0xFF # process code
        }

    def validate_register(self, register:int) -> bool:
        if f"r{register}" not in self.registers:
            self.registers["c0"] = 0xBB
            return False
        return True

    def validate_registers(self, *registers:int) -> bool:
        for reg in registers:
            if not self.validate_register(reg):
                self.registers["c0"] = 0xBB  # invalid register
                return False
        return True

    def step(self, process):
        opcode = self.MMU.read_uint8(process, self.registers["pc"])
        self.registers["pc"] += 1
        match opcode:
            case 0x00: #? [HALT]
                if self.mode != self.KERNEL:
                    self.registers["c0"] = 0xAA # Protection error
                else:
                    self.registers["c0"] = 0x00 # Halt signal


            case 0x01: #? [MOV] [rX] [immediate] : moves immediate to rX 
                reg = self.MMU.read_uint8(process, self.registers["pc"])
                self.registers["pc"] += 1
                if not self.validate_register(reg):
                    return
                bytesize = self.registers.get("b0", 1)
                value = 0
                for i in range(bytesize):
                    byte = self.MMU.read_uint8(process, self.registers["pc"] + i)
                    value |= (byte << (8 * i))  # little-endian
                self.registers["pc"] += bytesize
                self.registers[f"r{reg}"] = value
                self.registers["c0"] = 0xFF


            case 0x02: #? [ADD] [rX] [rY] : add rY to rX
                reg_x = self.MMU.read_uint8(process, self.registers["pc"])
                reg_y = self.MMU.read_uint8(process, self.registers["pc"]+1)
                self.registers["pc"] += 2
                if not self.validate_registers(reg_x, reg_y):
                    return
                x = self.registers[f"r{reg_x}"]
                y = self.registers[f"r{reg_y}"]
                result_full = x + y
                result = result_full & self.MASK
                self.registers[f"r{reg_x}"] = result
                self.registers["fz"] = int(result == 0)
                self.registers["fn"] = int(result & self.MSB != 0)
                self.registers["fc"] = int(result_full >> 32)
                self.registers["fo"] = int(((x ^ result) & (y ^ result) & self.MSB) != 0)


            case 0x03: #? [PUSH] [rX] : push from register to memory
                reg = self.MMU.read_uint8(process, self.registers["pc"])
                self.registers["pc"] += 1
                if not self.validate_register(reg):
                    return
                bytesize = self.registers.get("b0", 1)
                value = self.registers[f"r{reg}"]
                self.registers["sp"] -= bytesize
                for i in range(bytesize):
                    self.MMU.write_uint8(process, self.registers["sp"] + i, (value >> (8 * i)) & 0xFF)
                print(f"pid {process.pid} pushed {bytesize} bytes to memory")
                self.registers["c0"] = 0xFF


            case 0x04: #? [POP] [rX] : pop from memory to register
                reg = self.MMU.read_uint8(process, self.registers["pc"])
                self.registers["pc"] += 1
                if not self.validate_register(reg):
                    return
                bytesize = self.registers.get("b0", 1)
                value = 0
                for i in range(bytesize):
                    byte = self.MMU.read_uint8(process, self.registers["sp"] + i)
                    value |= byte << (8 * i) # little-endian
                print(f"pid {process.pid} popped {bytesize} bytes from memory")
                self.registers[f"r{reg}"] = value
                self.registers["sp"] += bytesize
                self.registers["c0"] = 0xFF


            case 0x05: #? [SET] b0 [immediate] : sets b0 to byte size to work with
                value = self.MMU.read_uint8(process, self.registers["pc"])
                self.registers["pc"] += 1
                self.registers["b0"] = value
                self.registers["c0"] = 0xFF


            case 0x06: #? [CALL] [addr] : call subroutine at addr
                bytesize = self.registers.get("b0", 2)
                addr = 0
                for i in range(bytesize):
                    byte = self.MMU.read_uint8(process, self.registers["pc"] + i)
                    addr |= (byte << (8 * i))  # little-endian
                self.registers["pc"] += bytesize
                ret_addr = self.registers["pc"]
                self.registers["sp"] -= bytesize
                for i in range(bytesize):
                    self.MMU.write_uint8(process, self.registers["sp"] + i, (ret_addr >> (8 * i)) & 0xFF)
                self.registers["pc"] = addr
                self.registers["c0"] = 0xFF


            case 0x07: #? [RET] : return from subroutine
                bytesize = self.registers.get("b0", 2)
                ret_addr = 0
                for i in range(bytesize):
                    byte = self.MMU.read_uint8(process, self.registers["sp"] + i)
                    ret_addr |= (byte << (8 * i))
                self.registers["sp"] += bytesize
                self.registers["pc"] = ret_addr
                self.registers["c0"] = 0xFF


            case 0x08: #? [MOVR] [rX] [rY] : move rY to rX
                reg_x = self.MMU.read_uint8(process, self.registers["pc"])
                reg_y = self.MMU.read_uint8(process, self.registers["pc"]+1)
                self.registers["pc"] += 2
                if not self.validate_registers(reg_x, reg_y):
                    return
                self.registers[f"r{reg_x}"] = self.registers[f"r{reg_y}"]
                self.registers["c0"] = 0xFF


            case 0x10: #? [SYS] [rX] : syscall with code from rX
                register = self.MMU.read_uint8(process, self.registers["pc"])
                if not self.validate_register(register):
                    return
                self.registers["pc"] += 1
                self.registers["c0"] = 0xD0 + register


            case _:
                self.registers["c0"] = 0xCC # Unknown opcode
