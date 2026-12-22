#pragma once

#include <cctype>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <unordered_map>
#include <vector>

namespace imf {

constexpr uint32_t IMF_V1_MAGIC = 0x494D4601; // "IMF\x01"
constexpr uint32_t IMF_V1_VERSION = 1;
constexpr uint32_t IMF_V2_VERSION = 2;

#pragma pack(push, 1)
struct IMFHeaderV1 {
    uint32_t magic;
    uint32_t version;
    uint64_t index_offset;
    uint64_t index_length;
    uint64_t data_offset;
    uint64_t data_length;
    uint32_t index_crc32;
    uint8_t  reserved[20];
};
static_assert(sizeof(IMFHeaderV1) == 64, "IMFHeaderV1 must be exactly 64 bytes");

struct IMFHeaderV2 {
    char     magic[8];          // "IMFMOD\x02\x00"
    uint32_t version;           // 2
    uint32_t header_size;       // 128
    uint64_t json_meta_offset;
    uint64_t json_meta_length;
    uint64_t tensor_data_offset;
    uint64_t tensor_data_length;
    uint64_t total_file_size;
    uint32_t tensor_count;
    uint32_t flags;
    uint64_t proof_cert_offset;
    uint64_t proof_cert_length;
    uint32_t payload_crc;
    uint8_t  reserved[44];
};
static_assert(sizeof(IMFHeaderV2) == 128, "IMFHeaderV2 must be exactly 128 bytes");
static_assert(offsetof(IMFHeaderV2, magic)              == 0,  "magic offset");
static_assert(offsetof(IMFHeaderV2, version)            == 8,  "version offset");
static_assert(offsetof(IMFHeaderV2, header_size)        == 12, "header_size offset");
static_assert(offsetof(IMFHeaderV2, json_meta_offset)   == 16, "json_meta_offset offset");
static_assert(offsetof(IMFHeaderV2, json_meta_length)   == 24, "json_meta_length offset");
static_assert(offsetof(IMFHeaderV2, tensor_data_offset) == 32, "tensor_data_offset offset");
static_assert(offsetof(IMFHeaderV2, tensor_data_length) == 40, "tensor_data_length offset");
static_assert(offsetof(IMFHeaderV2, total_file_size)    == 48, "total_file_size offset");
static_assert(offsetof(IMFHeaderV2, tensor_count)       == 56, "tensor_count offset");
static_assert(offsetof(IMFHeaderV2, flags)              == 60, "flags offset");
static_assert(offsetof(IMFHeaderV2, proof_cert_offset)  == 64, "proof_cert_offset offset");
static_assert(offsetof(IMFHeaderV2, proof_cert_length)  == 72, "proof_cert_length offset");
static_assert(offsetof(IMFHeaderV2, payload_crc)        == 80, "payload_crc offset");
static_assert(offsetof(IMFHeaderV2, reserved)           == 84, "reserved offset");
#pragma pack(pop)

struct TensorMetadata {
    std::string name;
    std::vector<int64_t> shape;
    std::string dtype;
    uint32_t encoding = 0;
    uint64_t offset = 0;
    uint64_t length = 0;
    uint32_t checksum = 0;
};

class IMFReader {
public:
    explicit IMFReader(const std::string& filepath) : filepath_(filepath) {
        fd_ = open(filepath.c_str(), O_RDONLY);
        if (fd_ < 0) {
            throw std::runtime_error("Failed to open IMF file: " + filepath);
        }

        struct stat sb;
        if (fstat(fd_, &sb) < 0) {
            close(fd_);
            throw std::runtime_error("Failed to stat IMF file: " + filepath);
        }
        file_size_ = static_cast<size_t>(sb.st_size);

        if (file_size_ < sizeof(IMFHeaderV1)) {
            close(fd_);
            throw std::runtime_error("File smaller than 64-byte IMF header");
        }

        mmap_ptr_ = static_cast<uint8_t*>(mmap(nullptr, file_size_, PROT_READ, MAP_SHARED, fd_, 0));
        if (mmap_ptr_ == MAP_FAILED) {
            close(fd_);
            throw std::runtime_error("Failed to mmap IMF file");
        }

        parse_header();
        parse_index();
    }

    ~IMFReader() {
        if (mmap_ptr_ && mmap_ptr_ != MAP_FAILED) {
            munmap(mmap_ptr_, file_size_);
        }
        if (fd_ >= 0) {
            close(fd_);
        }
    }

    IMFReader(const IMFReader&) = delete;
    IMFReader& operator=(const IMFReader&) = delete;

    const std::unordered_map<std::string, TensorMetadata>& get_tensors() const {
        return tensors_;
    }

    const std::vector<std::string>& tensor_order() const {
        return tensor_order_;
    }

    bool has_tensor(const std::string& name) const {
        return tensors_.find(name) != tensors_.end();
    }

    const TensorMetadata& get_metadata(const std::string& name) const {
        auto it = tensors_.find(name);
        if (it == tensors_.end()) {
            throw std::runtime_error("Tensor not found: " + name);
        }
        return it->second;
    }

    const uint8_t* get_tensor_data(const std::string& name) const {
        const auto& meta = get_metadata(name);
        uint64_t abs_offset = data_offset_ + meta.offset;
        if (abs_offset + meta.length > file_size_) {
            throw std::runtime_error("Tensor data out of bounds: " + name);
        }
        return mmap_ptr_ + abs_offset;
    }

    size_t num_tensors() const { return tensors_.size(); }
    size_t file_size() const { return file_size_; }
    uint32_t container_version() const { return version_; }

private:
    static bool is_v2_magic(const uint8_t* ptr) {
        static constexpr uint8_t kV2Magic[8] = {'I', 'M', 'F', 'M', 'O', 'D', 0x02, 0x00};
        return std::memcmp(ptr, kV2Magic, 8) == 0;
    }

    void parse_header() {
        if (is_v2_magic(mmap_ptr_)) {
            if (file_size_ < sizeof(IMFHeaderV2)) {
                throw std::runtime_error("File smaller than 128-byte IMF v2 header");
            }
            std::memcpy(&header_v2_, mmap_ptr_, sizeof(IMFHeaderV2));
            if (header_v2_.version != IMF_V2_VERSION || header_v2_.header_size < sizeof(IMFHeaderV2)) {
                throw std::runtime_error("Unsupported IMF v2 header metadata");
            }
            version_ = IMF_V2_VERSION;
            index_offset_ = header_v2_.json_meta_offset;
            index_length_ = header_v2_.json_meta_length;
            data_offset_ = header_v2_.tensor_data_offset;
            data_length_ = header_v2_.tensor_data_length;
            return;
        }

        std::memcpy(&header_v1_, mmap_ptr_, sizeof(IMFHeaderV1));
        if (header_v1_.magic != IMF_V1_MAGIC) {
            throw std::runtime_error("Invalid IMF magic number");
        }
        if (header_v1_.version != IMF_V1_VERSION) {
            throw std::runtime_error("Unsupported IMF version: " + std::to_string(header_v1_.version));
        }
        version_ = IMF_V1_VERSION;
        index_offset_ = header_v1_.index_offset;
        index_length_ = header_v1_.index_length;
        data_offset_ = header_v1_.data_offset;
        data_length_ = header_v1_.data_length;
    }

    static void skip_ws(const std::string& s, size_t& i) {
        while (i < s.size() && std::isspace(static_cast<unsigned char>(s[i]))) {
            ++i;
        }
    }

    static size_t find_key_colon(const std::string& obj, const std::string& key) {
        std::string needle = "\"" + key + "\"";
        size_t pos = 0;
        while ((pos = obj.find(needle, pos)) != std::string::npos) {
            size_t j = pos + needle.size();
            skip_ws(obj, j);
            if (j < obj.size() && obj[j] == ':') {
                ++j;
                skip_ws(obj, j);
                return j;
            }
            pos += needle.size();
        }
        return std::string::npos;
    }

    static std::string extract_string_field(const std::string& obj, const std::string& key) {
        size_t p = find_key_colon(obj, key);
        if (p == std::string::npos || p >= obj.size() || obj[p] != '"') return "";
        ++p;
        std::string out;
        while (p < obj.size() && obj[p] != '"') {
            if (obj[p] == '\\' && p + 1 < obj.size()) ++p;
            out.push_back(obj[p++]);
        }
        return out;
    }

    static uint64_t extract_u64_field(const std::string& obj, const std::string& key, uint64_t def = 0) {
        size_t p = find_key_colon(obj, key);
        if (p == std::string::npos || p >= obj.size()) return def;
        if (!std::isdigit(static_cast<unsigned char>(obj[p]))) return def;
        return std::stoull(obj.substr(p));
    }

    static std::vector<int64_t> extract_shape_field(const std::string& obj) {
        std::vector<int64_t> shape;
        size_t p = find_key_colon(obj, "shape");
        if (p == std::string::npos || p >= obj.size() || obj[p] != '[') return shape;
        size_t end = obj.find(']', p);
        if (end == std::string::npos) return shape;
        std::string inner = obj.substr(p + 1, end - p - 1);
        size_t i = 0;
        while (i < inner.size()) {
            while (i < inner.size() && (std::isspace(static_cast<unsigned char>(inner[i])) || inner[i] == ',')) ++i;
            if (i >= inner.size()) break;
            size_t start = i;
            if (inner[i] == '-') ++i;
            while (i < inner.size() && std::isdigit(static_cast<unsigned char>(inner[i]))) ++i;
            if (i > start) {
                shape.push_back(std::stoll(inner.substr(start, i - start)));
            } else {
                ++i;
            }
        }
        return shape;
    }

    void parse_index() {
        if (index_offset_ + index_length_ > file_size_) {
            throw std::runtime_error("Index exceeds file boundaries");
        }

        const char* raw = reinterpret_cast<const char*>(mmap_ptr_ + index_offset_);
        size_t actual_len = static_cast<size_t>(index_length_);
        // v2 pads metadata block with trailing NUL bytes up to page_align
        while (actual_len > 0 && raw[actual_len - 1] == '\0') {
            --actual_len;
        }
        std::string json_str(raw, actual_len);

        // Locate `"tensors": [` (whitespace-agnostic for compact v1 or indented v2)
        size_t t_val = find_key_colon(json_str, "tensors");
        if (t_val == std::string::npos || t_val >= json_str.size() || json_str[t_val] != '[') {
            throw std::runtime_error("Missing tensors array in IMF metadata");
        }

        size_t i = t_val + 1;
        while (i < json_str.size()) {
            skip_ws(json_str, i);
            if (i >= json_str.size() || json_str[i] == ']') break;
            if (json_str[i] == ',') { ++i; continue; }
            if (json_str[i] != '{') { ++i; continue; }

            size_t obj_start = i;
            int depth = 0;
            bool in_str = false;
            while (i < json_str.size()) {
                char c = json_str[i];
                if (c == '"' && (i == 0 || json_str[i - 1] != '\\')) {
                    in_str = !in_str;
                } else if (!in_str) {
                    if (c == '{') ++depth;
                    else if (c == '}') {
                        --depth;
                        if (depth == 0) { ++i; break; }
                    }
                }
                ++i;
            }
            std::string entry = json_str.substr(obj_start, i - obj_start);
            TensorMetadata meta;
            meta.name = extract_string_field(entry, "name");
            meta.dtype = extract_string_field(entry, "dtype");
            meta.encoding = static_cast<uint32_t>(extract_u64_field(entry, "encoding", 0));
            meta.offset = extract_u64_field(entry, "offset", 0);
            meta.length = extract_u64_field(entry, "length", 0);
            meta.checksum = static_cast<uint32_t>(extract_u64_field(entry, "checksum", 0));
            meta.shape = extract_shape_field(entry);
            if (!meta.name.empty()) {
                tensor_order_.push_back(meta.name);
                tensors_[meta.name] = std::move(meta);
            }
        }
    }

    std::string filepath_;
    int fd_ = -1;
    size_t file_size_ = 0;
    uint8_t* mmap_ptr_ = nullptr;
    uint32_t version_ = 0;
    uint64_t index_offset_ = 0;
    uint64_t index_length_ = 0;
    uint64_t data_offset_ = 0;
    uint64_t data_length_ = 0;
    IMFHeaderV1 header_v1_{};
    IMFHeaderV2 header_v2_{};
    std::vector<std::string> tensor_order_;
    std::unordered_map<std::string, TensorMetadata> tensors_;
};

} // namespace imf
