# PyHelios source repository

This is the source repository of PyHelios, the Python interface to the Helios C++ plant and
environmental simulation library: the Python package is in `pyhelios/`, the C interface it calls
through ctypes in `native/`, the native build in `pyhelios_build/` and `build_scripts/`, and the Helios
C++ library itself in the `helios-core/` git submodule.

**Before writing, reviewing, or debugging any code that calls the PyHelios API, read and follow
`docs/agents/pyhelios_agent_guide.md`.** This applies to an example in `docs/examples/`, a test, a doc
snippet, or a script the user hands you from anywhere. The guide holds the API conventions (units,
coordinate and angle conventions, call order, plug-in setup) and the pitfalls that produce wrong
results without an error.

The guide is written for an agent writing a user's own script. Three of its rules change inside this
repository:

- Editing PyHelios sources (`pyhelios/`, `native/`, `pyhelios_build/`, `build_scripts/`) is normal here.
- Never edit `helios-core/`. Native C++ fixes are made in the Helios repository, then the submodule
  pointer is advanced.
- The native library is built with `build_scripts/build_helios` (no arguments builds every plug-in),
  and tests run with `pytest`; `pytest.ini` and `conftest.py` define the markers each new test needs.

@docs/agents/pyhelios_agent_guide.md
