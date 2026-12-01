# S1 — GPU Software Stack

## 1. Hardware

| Component | Specification |
|---|---|
| GPU | NVIDIA Tesla T4 |
| GPU Memory | 15,360 MiB (15 GiB) |
| Compute Capability | 7.5 (`sm_75`) |

## 2. Software Stack

| Layer | Version / Information |
|---|---|
| Operating System | Linux 6.6.159+ |
| Python | 3.13.16 |
| NVIDIA Driver | 580.82.07 |
| PyTorch | 2.14.1+cu130 |
| CUDA Runtime (PyTorch) | 13.0 |
| cuDNN | 92800 |
| torchvision | 0.29.1+cu130 |

## 3. Hardware-to-Framework Stack

The execution stack is:

1. **GPU Hardware:** NVIDIA Tesla T4, Compute Capability 7.5.
2. **NVIDIA Driver:** communicates with and controls the GPU.
3. **CUDA Runtime:** provides the runtime environment for CUDA operations.
4. **cuDNN:** provides optimized deep-learning operations, including convolution.
5. **PyTorch:** uses CUDA and cuDNN to execute model operations.
6. **Application:** ResNet-18 training and inference pipeline.

## 4. Compatibility Questions

### 4.1 What happens if a PyTorch wheel is built for a newer CUDA version than the installed driver supports?

The CUDA runtime bundled with or required by the PyTorch wheel may be newer than the installed NVIDIA driver can support.

This can cause CUDA initialization or execution to fail. A typical error is:

`CUDA driver version is insufficient for CUDA runtime version`

The problem occurs at the CUDA Driver API / CUDA runtime compatibility layer, between the application framework and the NVIDIA driver. It is not primarily a Python syntax error or a model architecture error.

### 4.2 What happens if an image contains CUDA kernels compiled only for `sm_90` and runs on this GPU?

The Tesla T4 has Compute Capability 7.5 (`sm_75`), while `sm_90` targets a newer GPU architecture.

If the image contains only `sm_90` kernels and no compatible PTX or other compatible kernel implementation, the T4 cannot execute those kernels. A typical error is:

`no kernel image is available for execution on the device`

The issue is at the GPU kernel architecture / code-generation compatibility layer. The application needs kernels compiled for a compatible architecture, such as `sm_75`.

## 5. Environment Validation

The following checks passed on Google Colab:

- PyTorch detected CUDA successfully.
- CUDA was available to PyTorch.
- GPU detected: NVIDIA Tesla T4.
- Environment information was exported to `results/env.json`.