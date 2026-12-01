# S1 — GPU Pipeline Optimisation

## 1. Objective

The objective of S1 is to measure and optimise the ResNet-18 training and inference pipeline on an NVIDIA Tesla T4 GPU.

The baseline was measured before modifying the pipeline. Each experiment changed one configuration or implementation aspect at a time. Benchmark validity was checked using prediction agreement against the fixed reference.

All four benchmark runs achieved `agreement = 1.000` (100%), exceeding the required 98%.

## 2. Baseline Profile

The baseline profile showed:

| Metric | Result |
|---|---:|
| Data waiting time per step (median) | 8.9 ms |
| Move + compute time per step (median) | 22.6 ms |
| Total measured time per step | 31.5 ms |

The GPU profile showed the main CUDA time contributors:

| Operation | CUDA time |
|---|---:|
| `aten::convolution_backward` | 48.39% |
| `aten::cudnn_convolution` | 27.37% |
| `Optimizer.step` | 13.94% |

The profile indicates that convolution and backpropagation account for a large part of GPU execution time. Data waiting is also present, but the move-and-compute portion takes a larger share of the measured step time.

## 3. Benchmark Results

| Tag | Training throughput (img/s) | Training time (s) | Inference throughput (img/s) | p50 (ms) | p95 (ms) | Agreement |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 655 | 15.26 | 1743 | 3.52 | 3.96 | 1.000 |
| workers2 | 768 | 13.03 | 1022 | 10.08 | 12.97 | 1.000 |
| amp | 724 | 13.80 | 1271 | 4.74 | 5.94 | 1.000 |
| infer_amp | 783 | 12.80 | 1624 | 3.87 | 5.25 | 1.000 |

## 4. Optimisation Experiments

### 4.1 Experiment: workers2

**Observed bottleneck**

The baseline used `NUM_WORKERS = 0`. Data loading could potentially be parallelised using DataLoader worker processes.

**Change**

Changed:

`NUM_WORKERS = 0`

to:

`NUM_WORKERS = 2`

The same setting was used by both training and inference DataLoaders.

**Results**

- Training throughput increased from 655 to 768 img/s, approximately 17.2%.
- Training time decreased from 15.26 s to 13.03 s.
- Inference throughput decreased from 1743 to 1022 img/s, approximately 41.4%.
- Inference p95 increased from 3.96 ms to 12.97 ms.

**Analysis**

Using two workers improved training throughput but substantially degraded inference performance. The worker processes introduce overhead, particularly for the inference workload. Since the same `NUM_WORKERS` setting is shared by both DataLoaders, the change does not benefit every pipeline stage.

This experiment demonstrates that increasing the number of DataLoader workers does not necessarily improve overall performance.

### 4.2 Experiment: amp

**Observed bottleneck**

The baseline performed training using FP32. The Tesla T4 supports FP16 Tensor Core operations, so mixed-precision training was tested.

**Change**

Added automatic mixed precision using `torch.autocast` with `torch.float16` and gradient scaling using `torch.amp.GradScaler`.

The DataLoader worker count was restored to `NUM_WORKERS = 0`. Inference remained FP32.

**Results**

- Training throughput increased from 655 to 724 img/s, approximately 10.5%.
- Training time decreased from 15.26 s to 13.80 s.
- Inference throughput decreased from 1743 to 1271 img/s.
- Inference p95 increased from 3.96 ms to 5.94 ms.
- Prediction agreement remained 1.000.

**Analysis**

Mixed precision improved training throughput. However, inference performance was lower than the baseline. Since this experiment changed the training implementation and the benchmark includes both training and inference measurements, the inference result should be evaluated separately rather than assuming AMP training directly caused the inference slowdown.

### 4.3 Experiment: infer_amp

**Observed bottleneck**

The baseline inference path used FP32. FP16 autocast was tested to determine whether mixed precision could improve inference performance on the Tesla T4.

**Change**

Added `torch.autocast` with `torch.float16` inside `infer_step()`, enabled only when the input tensor is on a CUDA device.

Training was restored to the original FP32 implementation, and `NUM_WORKERS` remained 0.

**Results**

- Training throughput: 783 img/s.
- Training time: 12.80 s.
- Inference throughput decreased from 1743 to 1624 img/s, approximately 6.8%.
- Inference p95 increased from 3.96 ms to 5.25 ms.
- Prediction agreement remained 1.000.

**Analysis**

FP16 autocast did not improve inference throughput in this benchmark. The inference p95 latency was also higher than the baseline.

The training measurement was faster in this run, but the code change was limited to inference. Therefore, the training difference should be treated as benchmark variation rather than a demonstrated training optimisation.

## 5. Overall Evaluation

The baseline achieved the best inference performance among the four tested configurations:

- Highest inference throughput: 1743 img/s.
- Lowest inference p50: 3.52 ms.
- Lowest inference p95: 3.96 ms.
- Valid prediction agreement: 1.000.

The other experiments improved training throughput but reduced inference performance.

| Experiment | Training improvement | Inference result | Decision |
|---|---|---|---|
| workers2 | +17.2% | Throughput decreased significantly; p95 increased to 12.97 ms | Not selected |
| amp | +10.5% | Throughput and latency worsened | Not selected |
| infer_amp | Training measurement was higher, but not attributable to inference change | Throughput and latency worsened | Not selected |

## 6. Selected Configuration

The baseline configuration was selected for the final S1 export because it provided the best inference throughput and latency.

Selected benchmark:

`results/s1/bench_baseline.json`

Exported result:

`results/s1.json`

The selected result reported:

| Metric | Value |
|---|---:|
| GPU | Tesla T4 |
| Batch size | 16 |
| Inference throughput | 1742.96 img/s |
| p50 latency | 3.523 ms |
| p95 latency | 3.956 ms |
| Cold start | 0.205 s |
| Valid | true |

## 7. Conclusion

The experiments show that optimising one part of a GPU pipeline does not necessarily improve the complete workload.

Increasing DataLoader workers and enabling mixed precision improved some training measurements, but neither provided better inference latency than the baseline.

For this workload and the measured Tesla T4 environment, the baseline configuration was retained because it achieved the best inference throughput and p95 latency while maintaining 100% prediction agreement.