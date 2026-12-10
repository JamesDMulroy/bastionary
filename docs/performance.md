**Performance Notes**
===============

**Hot Paths**
------------

*   `train.py`: slow due to frequent I/O operations with Hugging Face Hub
*   `infer.py`: slow due to large model loading time

**Targets**
------------

*   Reduce I/O operations in `train.py`
    *   Preprocess data before loading into Hugging Face Hub
    *   Use caching to reduce Hub I/O
*   Optimize model loading in `infer.py`
    *   Use more efficient model loading mechanism

**Profiling Tools**
------------------

*   Run `py-spy`: a Python profiling tool to identify performance bottlenecks
*   Run `memory_profiler`: a memory profiling tool to identify memory leaks

**Known Regressions**
---------------------

*   None reported
*   Regression tests to be run to identify unknown regressions
*   Regression tests to be written to cover edge cases
