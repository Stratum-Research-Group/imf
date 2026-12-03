.PHONY: test test-forensics test-kernels test-clutch all

test:
	~/.local/share/mise/installs/uv/latest/.mise-bins/uv run python scripts/run_and_record_tests.py

test-forensics:
	~/.local/share/mise/installs/uv/latest/.mise-bins/uv run pytest tests/test_benchmark_forensic_regressions.py

test-kernels:
	~/.local/share/mise/installs/uv/latest/.mise-bins/uv run pytest tests/test_omni_block.py

test-clutch:
	mkdir -p build
	nvcc -O3 -arch=sm_120 --shared -Xcompiler -fPIC csrc/fused_blackwell_symplectic_clutch.cu -o build/libfused_symplectic_clutch.so
	lake env lean lean/IMF/SymplecticClutchSpec.lean
	uv run pytest tests/test_symplectic_clutch.py -v
