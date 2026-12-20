# TVM Integration Tests

## Models
The TFLite models are the same models used by the TFLM integration tests. They are taken directly from the the [MLPerf Tiny](https://github.com/mlcommons/tiny/tree/master/benchmark/training) benchmarks and renamed to simplify the scripts:
- `kws_ref_model.tflite` -> `aww.tflite`
- `pretrainedResnet_quant.tflite` -> `ic.tflite`
- `ad01_int8.tflite` -> `toy.tflite`
- `vww_96_int8.tflite` -> `vww.tflite`

## TVM compiler

On a clean checkout, `setup_tvm.sh` builds PhilippvK's TVM 0.18 fork at
`98fd6b8a4`. Its CMSIS-NN code generator allocates the scratch buffer used by
s8 fully connected layers on the Cortex-M55 target. The build requires CMake,
Ninja, LLVM development files (`llvm-config`), a C++ compiler, and Python 3.10.
CI caches the generated model libraries and shares them across the test matrix.

To use an existing build, set `TVM_SOURCE_DIR` to its checkout with the library
in `build/`. With no local checkout selected, setting `TVM_VERSION` explicitly
selects a published wheel.
