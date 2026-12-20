# TVM Integration Tests

## Models
The TFLite models are the same models used by the TFLM integration tests. They are taken directly from the the [MLPerf Tiny](https://github.com/mlcommons/tiny/tree/master/benchmark/training) benchmarks and renamed to simplify the scripts:
- `kws_ref_model.tflite` -> `aww.tflite`
- `pretrainedResnet_quant.tflite` -> `ic.tflite`
- `ad01_int8.tflite` -> `toy.tflite`
- `vww_96_int8.tflite` -> `vww.tflite`

## TVM compiler

On a clean checkout, `setup_tvm.sh` installs the Linux x86-64 wheel
`tvm-philippvk==0.18.0.20261220.2` from [PhilippvK's wheel index](https://philippvk.github.io/tlc-pack.github.io/wheels).
Its CMSIS-NN code generator allocates the scratch buffer used by s8 fully
connected layers on the Cortex-M55 target. CI uses Python 3.10 and caches
the generated model libraries across the test matrix.

To use an existing TVM build, set `TVM_SOURCE_DIR` to its checkout with the
library in `build/`. With no local checkout selected, `TVM_VERSION` selects
a legacy wheel from the `tvm` distribution.
