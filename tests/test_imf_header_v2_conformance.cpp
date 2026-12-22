#include <cassert>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

#include "csrc/imf_reader.hpp"

namespace {

std::vector<uint8_t> hex_to_bytes(const std::string& hex) {
    assert(hex.size() == 256);
    std::vector<uint8_t> out(128);
    for (size_t i = 0; i < 128; ++i) {
        out[i] = static_cast<uint8_t>(std::stoul(hex.substr(2 * i, 2), nullptr, 16));
    }
    return out;
}

imf::IMFHeaderV2 decode_v2(const std::string& hex) {
    auto bytes = hex_to_bytes(hex);
    imf::IMFHeaderV2 hdr{};
    std::memcpy(&hdr, bytes.data(), sizeof(imf::IMFHeaderV2));
    return hdr;
}

}  // namespace

int main() {
    static_assert(sizeof(imf::IMFHeaderV2) == 128, "IMFHeaderV2 must be 128 bytes");
    const std::string zeros44(88, '0');

    // 1. Minimal valid header
    {
        auto h = decode_v2(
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
            "00000000" + zeros44);
        assert(std::memcmp(h.magic, "IMFMOD\x02\x00", 8) == 0);
        assert(h.version == 2);
        assert(h.header_size == 128);
        assert(h.json_meta_offset == 128);
        assert(h.json_meta_length == 256);
        assert(h.tensor_data_offset == 4096);
        assert(h.tensor_data_length == 8192);
        assert(h.total_file_size == 12288);
        assert(h.tensor_count == 4);
        assert(h.flags == 1);
        assert(h.proof_cert_offset == 0);
        assert(h.proof_cert_length == 0);
        assert(h.payload_crc == 0);
    }

    // 2. Non-zero proof_cert_offset
    {
        auto h = decode_v2(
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
            "00000000" + zeros44);
        assert(std::memcmp(h.magic, "IMFMOD\x02\x00", 8) == 0);
        assert(h.version == 2);
        assert(h.header_size == 128);
        assert(h.json_meta_offset == 128);
        assert(h.json_meta_length == 512);
        assert(h.tensor_data_offset == 4096);
        assert(h.tensor_data_length == 16384);
        assert(h.total_file_size == 20480);
        assert(h.tensor_count == 8);
        assert(h.flags == 1);
        assert(h.proof_cert_offset == 20480);
        assert(h.proof_cert_length == 1024);
        assert(h.payload_crc == 0);
    }

    // 3. Non-zero payload_crc
    {
        auto h = decode_v2(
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
            "efbeadde" + zeros44);
        assert(std::memcmp(h.magic, "IMFMOD\x02\x00", 8) == 0);
        assert(h.version == 2);
        assert(h.header_size == 128);
        assert(h.json_meta_offset == 128);
        assert(h.json_meta_length == 1024);
        assert(h.tensor_data_offset == 4096);
        assert(h.tensor_data_length == 65536);
        assert(h.total_file_size == 69632);
        assert(h.tensor_count == 16);
        assert(h.flags == 1);
        assert(h.proof_cert_offset == 0);
        assert(h.proof_cert_length == 0);
        assert(h.payload_crc == 0xDEADBEEF);
    }

    return 0;
}
