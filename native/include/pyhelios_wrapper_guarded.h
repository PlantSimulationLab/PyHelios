// PyHelios C Interface - exception guard helpers shared by plugin wrappers (C++ only)
//
// Every extern "C" function runs its body through guarded()/guardedVoid(), which clears the
// error state and translates any exception into an error code and message, so that no C++
// exception crosses into Python. Argument problems detected in the wrapper throw
// std::invalid_argument; errors raised by Helios (helios_runtime_error) are std::runtime_error
// and already name the C++ method.

#ifndef PYHELIOS_WRAPPER_GUARDED_H
#define PYHELIOS_WRAPPER_GUARDED_H

#ifdef __cplusplus

#include "pyhelios_wrapper_common.h"
#include <cstring>
#include <exception>
#include <stdexcept>
#include <string>
#include <vector>

namespace pyhelios_guarded {

    template<typename R, typename F>
    R guarded(const char *function, R failure_value, F &&body) {
        try {
            clearError();
            return body();
        } catch (const std::invalid_argument &e) {
            setError(PYHELIOS_ERROR_INVALID_PARAMETER, std::string("ERROR (") + function + "): " + e.what());
        } catch (const std::exception &e) {
            setError(PYHELIOS_ERROR_RUNTIME, e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, std::string("ERROR (") + function + "): Unknown error.");
        }
        return failure_value;
    }

    template<typename F>
    void guardedVoid(const char *function, F &&body) {
        guarded<int>(function, 0, [&]() {
            body();
            return 0;
        });
    }

    template<typename T>
    T *requirePointer(T *ptr, const char *name) {
        if (!ptr) {
            throw std::invalid_argument(std::string(name) + " pointer is null");
        }
        return ptr;
    }

    //! Copy a string into a caller buffer of the given capacity, raising if it does not fit
    inline void copyString(const std::string &value, char *buffer, unsigned int capacity, const char *name) {
        requirePointer(buffer, name);
        if (value.size() + 1 > capacity) {
            throw std::invalid_argument(std::string(name) + " buffer of " + std::to_string(capacity) + " characters is too small for '" + value + "'");
        }
        std::memcpy(buffer, value.c_str(), value.size() + 1);
    }

    //! Copy a vector into a caller buffer that must hold exactly expected values
    template<typename T>
    void copyOut(const std::vector<T> &values, T *out, size_t expected, const char *name) {
        requirePointer(out, name);
        if (values.size() != expected) {
            throw std::runtime_error(std::string("ERROR (PyHelios): ") + name + " has " + std::to_string(values.size()) + " values, expected " + std::to_string(expected));
        }
        if (!values.empty()) {
            std::memcpy(out, values.data(), values.size() * sizeof(T));
        }
    }

} // namespace pyhelios_guarded

#endif // __cplusplus

#endif // PYHELIOS_WRAPPER_GUARDED_H
