#!/usr/bin/env python3
"""Run a WASI (preview1) module with the `wasmtime` Python package and time it.

Usage: python3 run_wasm.py MODULE.wasm [ARGS...]

The module's stdout/stderr are passed through. After the run, one line is
written to stderr so callers can separate module compilation from execution:

    WASM_TIMING compile=0.412s run=0.051s

`compile` is Cranelift compilation of the module; `run` is instantiation plus
`_start`. Install the runtime with `pip install wasmtime`.
"""

import sys
import time

try:
    import wasmtime
except ImportError:  # pragma: no cover - depends on the environment
    sys.stderr.write("run_wasm.py: the `wasmtime` Python package is not installed (pip install wasmtime)\n")
    sys.exit(2)


def main() -> int:
    if len(sys.argv) < 2:
        sys.stderr.write(__doc__)
        return 2
    path = sys.argv[1]
    engine = wasmtime.Engine()

    t0 = time.perf_counter()
    module = wasmtime.Module.from_file(engine, path)
    t1 = time.perf_counter()

    linker = wasmtime.Linker(engine)
    linker.define_wasi()
    store = wasmtime.Store(engine)
    wasi = wasmtime.WasiConfig()
    wasi.inherit_stdout()
    wasi.inherit_stderr()
    wasi.argv = [path] + sys.argv[2:]
    store.set_wasi(wasi)

    t2 = time.perf_counter()
    code = 0
    try:
        instance = linker.instantiate(store, module)
        instance.exports(store)["_start"](store)
    except wasmtime.ExitTrap as exit_trap:
        code = exit_trap.code
    except wasmtime.Trap as trap:
        sys.stderr.write(f"run_wasm.py: trap: {trap}\n")
        code = 1
    t3 = time.perf_counter()

    sys.stdout.flush()
    sys.stderr.write(f"WASM_TIMING compile={t1 - t0:.3f}s run={t3 - t2:.3f}s\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
