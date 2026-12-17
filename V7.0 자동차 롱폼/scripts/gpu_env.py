# -*- coding: utf-8 -*-
"""GPU 환경(2026-11-04): E:/asr_venv = torch 2.11.0+cu128 · torchvision · open_clip_torch · faster-whisper
                         + pip nvidia-cublas-cu12 · nvidia-cudnn-cu12(9)  (RTX 2070 8GB)
사용: GPU 가 필요한 스크립트는 E:/asr_venv/Scripts/python.exe 로 실행하고, 맨 앞에서
    import gpu_env; gpu_env.setup()        # cuBLAS·cuDNN DLL 경로 등록(안 하면 'cublas64_12.dll is not found')
    dev = gpu_env.device()                 # "cuda" 또는 "cpu"
시스템 파이썬(C:/…/Python314)은 CPU torch 뿐 — CLIP 이 20배 이상 느리다.
큰 패키지를 pip 로 설치할 땐 TMP/TEMP/PIP_CACHE_DIR 를 E:/pip_tmp·E:/pip_cache 로(C 임시폴더가 꽉 차 실패한 적 있음)."""
import os
GPU_PY = r"E:/asr_venv/Scripts/python.exe"

def setup():
    for mod in ("nvidia.cublas", "nvidia.cudnn"):
        try:
            m = __import__(mod, fromlist=["x"]); b = os.path.join(m.__path__[0], "bin")
            if os.path.isdir(b):
                os.add_dll_directory(b); os.environ["PATH"] = b + ";" + os.environ.get("PATH", "")
        except Exception:
            pass
    try:
        import torch
        lib = os.path.join(os.path.dirname(torch.__file__), "lib")
        os.add_dll_directory(lib); os.environ["PATH"] = lib + ";" + os.environ["PATH"]
    except Exception:
        pass

def device():
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"
