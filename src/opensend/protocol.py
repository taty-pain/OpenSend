import asyncio
import json 
import os 
import struct
import iroh

ALPN = b"opensend/0"
CHUNK = 1 << 20
MAX_HEADER = 64 * 1024

def init_runtime():
    iroh.iroh_ffi.uniffi_set_event_loop(asyncio.get_running_loop())

def preset(relay: bool):
    return iroh.preset_n0() if relay else iroh.preset_n0_disable_relay()

def encode_header(name: str, size: int) -> bytes:
    meta = json.dumps({"name": name, "size": size}).encode()
    return struct.pack(">I", len(meta)) + meta

async def read_header(rx) -> tuple[str, int]:
    (length,) = struct.unpack(">I", bytes(await rx.read_exact(4)))
    if length > MAX_HEADER:
        raise ValueError("Header too large")
    meta = json.loads(bytes(await rx.read_exact(length)))
    name = os.path.basename(meta["name"]) or "file"
    return name, int(meta["size"])