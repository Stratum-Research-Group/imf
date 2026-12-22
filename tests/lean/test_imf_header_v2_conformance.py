import struct
from imf.imf_container import IMF_V2_MAGIC, IMF_V2_VERSION, IMF_V2_HEADER_SIZE

V2_HEADER_STRUCT = struct.Struct("<8sIIQQQQQIIQQI44s")

CASES = [
    (
        "minimal",
        "494d464d4f440200"
        "02000000"
        "80000000"
        "8000000000000000"
        "0001000000000000"
        "0010000000000000"
        "0020000000000000"
        "0030000000000000"
        "04000000"
        "01000000"
        "0000000000000000"
        "0000000000000000"
        "00000000"
        + "00" * 44,
        {
            "magic": IMF_V2_MAGIC,
            "version": IMF_V2_VERSION,
            "header_size": IMF_V2_HEADER_SIZE,
            "json_meta_offset": 128,
            "json_meta_length": 256,
            "tensor_data_offset": 4096,
            "tensor_data_length": 8192,
            "total_file_size": 12288,
            "tensor_count": 4,
            "flags": 1,
            "proof_cert_offset": 0,
            "proof_cert_length": 0,
            "payload_crc": 0,
        },
    ),
    (
        "proof_cert",
        "494d464d4f440200"
        "02000000"
        "80000000"
        "8000000000000000"
        "0002000000000000"
        "0010000000000000"
        "0040000000000000"
        "0050000000000000"
        "08000000"
        "01000000"
        "0050000000000000"
        "0004000000000000"
        "00000000"
        + "00" * 44,
        {
            "magic": IMF_V2_MAGIC,
            "version": IMF_V2_VERSION,
            "header_size": IMF_V2_HEADER_SIZE,
            "json_meta_offset": 128,
            "json_meta_length": 512,
            "tensor_data_offset": 4096,
            "tensor_data_length": 16384,
            "total_file_size": 20480,
            "tensor_count": 8,
            "flags": 1,
            "proof_cert_offset": 20480,
            "proof_cert_length": 1024,
            "payload_crc": 0,
        },
    ),
    (
        "payload_crc",
        "494d464d4f440200"
        "02000000"
        "80000000"
        "8000000000000000"
        "0004000000000000"
        "0010000000000000"
        "0000010000000000"
        "0010010000000000"
        "10000000"
        "01000000"
        "0000000000000000"
        "0000000000000000"
        "efbeadde"
        + "00" * 44,
        {
            "magic": IMF_V2_MAGIC,
            "version": IMF_V2_VERSION,
            "header_size": IMF_V2_HEADER_SIZE,
            "json_meta_offset": 128,
            "json_meta_length": 1024,
            "tensor_data_offset": 4096,
            "tensor_data_length": 65536,
            "total_file_size": 69632,
            "tensor_count": 16,
            "flags": 1,
            "proof_cert_offset": 0,
            "proof_cert_length": 0,
            "payload_crc": 0xDEADBEEF,
        },
    ),
]


def test_imf_header_v2_conformance():
    assert V2_HEADER_STRUCT.size == 128
    for name, hex_str, expected in CASES:
        raw = bytes.fromhex(hex_str)
        assert len(raw) == 128, f"{name}: expected 128 bytes, got {len(raw)}"
        (
            magic,
            version,
            header_size,
            json_meta_offset,
            json_meta_length,
            tensor_data_offset,
            tensor_data_length,
            total_file_size,
            tensor_count,
            flags,
            proof_cert_offset,
            proof_cert_length,
            payload_crc,
            reserved,
        ) = V2_HEADER_STRUCT.unpack(raw)

        assert magic == expected["magic"], name
        assert version == expected["version"], name
        assert header_size == expected["header_size"], name
        assert json_meta_offset == expected["json_meta_offset"], name
        assert json_meta_length == expected["json_meta_length"], name
        assert tensor_data_offset == expected["tensor_data_offset"], name
        assert tensor_data_length == expected["tensor_data_length"], name
        assert total_file_size == expected["total_file_size"], name
        assert tensor_count == expected["tensor_count"], name
        assert flags == expected["flags"], name
        assert proof_cert_offset == expected["proof_cert_offset"], name
        assert proof_cert_length == expected["proof_cert_length"], name
        assert payload_crc == expected["payload_crc"], name
        assert reserved == b"\x00" * 44, name
