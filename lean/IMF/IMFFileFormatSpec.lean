/-
IMF Specification: The .imf Model File Format & ETH Uncrossing Bounds.
Proves the formal layout, header integrity, and bit-level invariant guarantees
of the Interaction Model Foundations (.imf) binary container.
-/

import Mathlib

namespace IMF

/-- Magic bytes for the IMF container: "IMF\x01" -/
def IMF_MAGIC : Nat := 0x494D4601

/-- Magic bytes for the IMF v2 container: "IMFMOD\x02\x00" -/
def IMF_V2_MAGIC : Nat := 0x494D464D4F440200

/-- Container Compression & Representation Encoding (aligned with `imf_container.py:35-44`). -/
inductive IMFEncoding
  | RawBit        : IMFEncoding  -- 1: 1-bit binary factor (±1 packed 8 or 32 per word)
  | PlqE8         : IMFEncoding  -- 2: 8D Gosset Polytope Lattice Indices (240 roots)
  | PlqLeech24    : IMFEncoding  -- 3: 24D Leech Lattice Indices (Lambda_24 sphere packing)
  | LittleBit2    : IMFEncoding  -- 4: Factorized Dual-SVID: (U_pack, V_pack, h, l, g)
  | Fp4E2m1       : IMFEncoding  -- 5: 4-bit floating point (Blackwell native NV_FP4)
  | Int4Lattice   : IMFEncoding  -- 6: 4-bit packed signed integer [-8, 7]
  | Float16Scales : IMFEncoding  -- 7: 16-bit float scales (h, l, g)
  | BFloat16      : IMFEncoding  -- 8: 16-bit brain float
  | Float32       : IMFEncoding  -- 9: 32-bit continuous float
  | Int8Block     : IMFEncoding  -- 10: 8-bit signed integer with block scales
deriving DecidableEq, Repr

def IMFEncoding.toTag : IMFEncoding → Nat
  | .RawBit        => 1
  | .PlqE8         => 2
  | .PlqLeech24    => 3
  | .LittleBit2    => 4
  | .Fp4E2m1       => 5
  | .Int4Lattice   => 6
  | .Float16Scales => 7
  | .BFloat16      => 8
  | .Float32       => 9
  | .Int8Block     => 10

def IMFEncoding.fromTag : Nat → Option IMFEncoding
  | 1  => some .RawBit
  | 2  => some .PlqE8
  | 3  => some .PlqLeech24
  | 4  => some .LittleBit2
  | 5  => some .Fp4E2m1
  | 6  => some .Int4Lattice
  | 7  => some .Float16Scales
  | 8  => some .BFloat16
  | 9  => some .Float32
  | 10 => some .Int8Block
  | _  => none

theorem imf_encoding_roundtrip (e : IMFEncoding) :
    IMFEncoding.fromTag (IMFEncoding.toTag e) = some e := by
  cases e <;> rfl

/-- Container Header structure (64 bytes aligned). -/
structure IMFHeader where
  magic         : Nat
  format_version: Nat
  model_dim     : Nat
  num_layers    : Nat
  num_heads     : Nat
  polytope_dim  : Nat
  num_experts   : Nat
  total_params  : Nat

/-- Validates magic number and alignment. -/
def validate_imf_header (h : IMFHeader) : Bool :=
  (h.magic == IMF_MAGIC) && (h.format_version == 1) && (h.model_dim > 0) && (h.num_layers > 0)

theorem imf_header_magic_correct (h : IMFHeader) (h_magic : h.magic = IMF_MAGIC)
    (h_ver : h.format_version = 1) (h_dim : h.model_dim > 0) (h_layers : h.num_layers > 0) :
    validate_imf_header h = true := by
  dsimp [validate_imf_header]
  rw [h_magic, h_ver]
  simp [IMF_MAGIC, h_dim, h_layers]

/-- Container v2 Header structure (128 bytes aligned, matching `imf_container.py` and `csrc/imf_reader.hpp`). -/
structure IMFHeaderV2 where
  magic              : Nat
  version            : Nat
  header_size        : Nat
  json_meta_offset   : Nat
  json_meta_length   : Nat
  tensor_data_offset : Nat
  tensor_data_length : Nat
  total_file_size    : Nat
  tensor_count       : Nat
  flags              : Nat
  proof_cert_offset  : Nat
  proof_cert_length  : Nat
  payload_crc        : Nat
  reserved           : Nat

/-- Exact byte size of `IMFHeaderV2` summed from the C++ `IMFHeaderV2` layout in `csrc/imf_reader.hpp`. -/
def header_v2_byte_size : Nat :=
  8 + 4 + 4 + 8 + 8 + 8 + 8 + 8 + 4 + 4 + 8 + 8 + 4 + 44

/-- Byte-level layout of `IMFHeaderV2`: `(field_name, offset, width)` matching `csrc/imf_reader.hpp`. -/
def header_v2_layout : List (String × Nat × Nat) :=
  [ ("magic",              0,  8)
  , ("version",            8,  4)
  , ("header_size",        12, 4)
  , ("json_meta_offset",   16, 8)
  , ("json_meta_length",   24, 8)
  , ("tensor_data_offset", 32, 8)
  , ("tensor_data_length", 40, 8)
  , ("total_file_size",    48, 8)
  , ("tensor_count",       56, 4)
  , ("flags",              60, 4)
  , ("proof_cert_offset",  64, 8)
  , ("proof_cert_length",  72, 8)
  , ("payload_crc",        80, 4)
  , ("reserved",           84, 44)
  ]

def layout_contiguous : List (String × Nat × Nat) → Bool
  | [] => true
  | [_] => true
  | (_, off1, w1) :: (n2, off2, w2) :: rest =>
    (off2 == off1 + w1) && layout_contiguous ((n2, off2, w2) :: rest)

theorem header_v2_layout_contiguous :
    layout_contiguous header_v2_layout = true := by
  decide

def layout_end (l : List (String × Nat × Nat)) : Nat :=
  match l.getLast? with
  | some (_, off, w) => off + w
  | none => 0

theorem header_v2_layout_end_eq :
    layout_end header_v2_layout = 128 := by
  decide

def layout_offset (name : String) (l : List (String × Nat × Nat)) : Option Nat :=
  (l.find? (fun (n, _, _) => n == name)).map (fun (_, off, _) => off)

theorem offset_magic              : layout_offset "magic"              header_v2_layout = some 0  := rfl
theorem offset_version            : layout_offset "version"            header_v2_layout = some 8  := rfl
theorem offset_header_size        : layout_offset "header_size"        header_v2_layout = some 12 := rfl
theorem offset_json_meta_offset   : layout_offset "json_meta_offset"   header_v2_layout = some 16 := rfl
theorem offset_json_meta_length   : layout_offset "json_meta_length"   header_v2_layout = some 24 := rfl
theorem offset_tensor_data_offset : layout_offset "tensor_data_offset" header_v2_layout = some 32 := rfl
theorem offset_tensor_data_length : layout_offset "tensor_data_length" header_v2_layout = some 40 := rfl
theorem offset_total_file_size    : layout_offset "total_file_size"    header_v2_layout = some 48 := rfl
theorem offset_tensor_count       : layout_offset "tensor_count"       header_v2_layout = some 56 := rfl
theorem offset_flags              : layout_offset "flags"              header_v2_layout = some 60 := rfl
theorem offset_proof_cert_offset  : layout_offset "proof_cert_offset"  header_v2_layout = some 64 := rfl
theorem offset_proof_cert_length  : layout_offset "proof_cert_length"  header_v2_layout = some 72 := rfl
theorem offset_payload_crc        : layout_offset "payload_crc"        header_v2_layout = some 80 := rfl
theorem offset_reserved           : layout_offset "reserved"           header_v2_layout = some 84 := rfl

private def hexDigit (n : Nat) : Char :=
  if n < 10 then Char.ofNat ('0'.toNat + n)
  else Char.ofNat ('a'.toNat + (n - 10))

private def byteToHex (b : Nat) : String :=
  String.ofList [hexDigit ((b % 256) / 16), hexDigit (b % 16)]

private def natToBEHex (n bytes : Nat) : String :=
  (List.range bytes).reverse.foldl (fun acc i => acc ++ byteToHex ((n >>> (8 * i)) % 256)) ""

private def natToLEHex (n bytes : Nat) : String :=
  (List.range bytes).foldl (fun acc i => acc ++ byteToHex ((n >>> (8 * i)) % 256)) ""

/-- Renders the 128-byte v2 header in `csrc/imf_reader.hpp` field order:
    `magic` as 8 raw bytes (`"IMFMOD\x02\x00"`), integer fields little-endian, `reserved` as 44 zero bytes. -/
def header_v2_hex (h : IMFHeaderV2) : String :=
  natToBEHex h.magic 8 ++
  natToLEHex h.version 4 ++
  natToLEHex h.header_size 4 ++
  natToLEHex h.json_meta_offset 8 ++
  natToLEHex h.json_meta_length 8 ++
  natToLEHex h.tensor_data_offset 8 ++
  natToLEHex h.tensor_data_length 8 ++
  natToLEHex h.total_file_size 8 ++
  natToLEHex h.tensor_count 4 ++
  natToLEHex h.flags 4 ++
  natToLEHex h.proof_cert_offset 8 ++
  natToLEHex h.proof_cert_length 8 ++
  natToLEHex h.payload_crc 4 ++
  String.ofList (List.replicate 88 '0')

def example_v2_minimal : IMFHeaderV2 :=
  { magic := IMF_V2_MAGIC, version := 2, header_size := 128
  , json_meta_offset := 128, json_meta_length := 256
  , tensor_data_offset := 4096, tensor_data_length := 8192
  , total_file_size := 12288, tensor_count := 4, flags := 1
  , proof_cert_offset := 0, proof_cert_length := 0
  , payload_crc := 0, reserved := 0 }

def example_v2_proof_cert : IMFHeaderV2 :=
  { magic := IMF_V2_MAGIC, version := 2, header_size := 128
  , json_meta_offset := 128, json_meta_length := 512
  , tensor_data_offset := 4096, tensor_data_length := 16384
  , total_file_size := 20480, tensor_count := 8, flags := 1
  , proof_cert_offset := 20480, proof_cert_length := 1024
  , payload_crc := 0, reserved := 0 }

def example_v2_payload_crc : IMFHeaderV2 :=
  { magic := IMF_V2_MAGIC, version := 2, header_size := 128
  , json_meta_offset := 128, json_meta_length := 1024
  , tensor_data_offset := 4096, tensor_data_length := 65536
  , total_file_size := 69632, tensor_count := 16, flags := 1
  , proof_cert_offset := 0, proof_cert_length := 0
  , payload_crc := 0xDEADBEEF, reserved := 0 }

#eval header_v2_hex example_v2_minimal
#eval header_v2_hex example_v2_proof_cert
#eval header_v2_hex example_v2_payload_crc

theorem header_v2_byte_size_eq_layout :
    header_v2_byte_size = (header_v2_layout.foldl (fun acc (_, _, w) => acc + w) 0) := by
  rfl

theorem header_v2_byte_size_eq : header_v2_byte_size = 128 := by
  rw [header_v2_byte_size_eq_layout]
  decide

/-- Validates v2 magic number, version, layout-derived header size, and section layout. -/
def validate_imf_header_v2 (h : IMFHeaderV2) : Bool :=
  (h.magic == IMF_V2_MAGIC) && (h.version == 2) && (h.header_size == header_v2_byte_size) &&
  (h.tensor_data_offset >= h.json_meta_offset + h.json_meta_length) &&
  (h.total_file_size == h.tensor_data_offset + h.tensor_data_length)

theorem imf_header_v2_valid (h : IMFHeaderV2)
    (h_magic : h.magic = IMF_V2_MAGIC)
    (h_ver : h.version = 2)
    (h_size : h.header_size = header_v2_byte_size)
    (h_off : h.tensor_data_offset ≥ h.json_meta_offset + h.json_meta_length)
    (h_total : h.total_file_size = h.tensor_data_offset + h.tensor_data_length) :
    validate_imf_header_v2 h = true := by
  dsimp [validate_imf_header_v2]
  rw [h_magic, h_ver, h_size, h_total]
  simp [IMF_V2_MAGIC, h_off]

/-- Dual-Path LittleBit / Polytope Layer Size Accounting:
    Computes exact byte footprint for a 2-path factorized linear layer:
    2 paths * [ (d_in * r + d_out * r) / 8  +  2 * (d_in + d_out + r) ] -/
def imf_layer_byte_footprint (d_in d_out r : Nat) : Nat :=
  2 * ((d_in * r + d_out * r) / 8 + 2 * (d_in + d_out + r))

/-- Theorem: For d_in=2048, d_out=8192, rank r=64, layer size is strictly < 250KB (vs 33.5MB FP16). -/
theorem imf_layer_sub_250kb :
    imf_layer_byte_footprint 2048 8192 64 < 250000 := by
  dsimp [imf_layer_byte_footprint]
  decide

/-- Theorem: Over 160x compression over standard dense FP16 weights. -/
theorem imf_compression_over_160x :
    let dense_fp16 := 2048 * 8192 * 2  -- 33,554,432 bytes (33.5 MB)
    let imf_bytes  := imf_layer_byte_footprint 2048 8192 64 -- 205,056 bytes (0.205 MB)
    dense_fp16 / imf_bytes >= 160 := by
  dsimp [imf_layer_byte_footprint]
  decide

/-- Real-valued dual-path compression ratio bound: if `dense ≥ 160 * imf` and `imf > 0`,
    then `dense / imf ≥ 160` in `ℝ`. -/
theorem imf_real_compression_ratio (dense imf_bytes : ℝ) (himf : 0 < imf_bytes)
    (h160 : 160 * imf_bytes ≤ dense) :
    160 ≤ dense / imf_bytes :=
  (le_div_iff₀ himf).mpr h160

#print axioms imf_real_compression_ratio

end IMF
