import os
from Ascon_AEAD128 import mac, NONCE_BYTES
from BootRomController import MANIFEST_BYTES, WORD_BYTES
from Top import DEVICE_KEY, TAG_POS

PAYLOAD_OFFSET = 0x40

PROGRAM = """READ  0x00000100 $r1
WRITE 0x00000200 $r1
HALT
"""


def build_image(program: str, key: bytes) -> bytes:
    payload = program.encode("ascii")
    pad = (WORD_BYTES - len(payload) % WORD_BYTES) % WORD_BYTES
    payload += b"\n" * pad
    nonce = os.urandom(NONCE_BYTES)
    tag = mac(key, nonce, payload)
    manifest = (PAYLOAD_OFFSET.to_bytes(4, "little")
                + len(payload).to_bytes(4, "little")
                + nonce
                + tag)
    gap = bytes(PAYLOAD_OFFSET - MANIFEST_BYTES)
    return manifest + gap + payload


def corrupt_tag(image: bytes) -> bytes:
    bad = bytearray(image)
    bad[TAG_POS] ^= 0x01
    return bytes(bad)


if __name__ == "__main__":
    valid = build_image(PROGRAM, DEVICE_KEY)
    invalid = corrupt_tag(valid)
    with open("valid_image.bin", "wb") as f:
        f.write(valid)
    with open("invalid_image.bin", "wb") as f:
        f.write(invalid)
    print(f"valid_image.bin   {len(valid)} bytes")
    print(f"invalid_image.bin {len(invalid)} bytes")