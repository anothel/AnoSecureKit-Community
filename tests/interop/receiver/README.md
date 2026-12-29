<!-- SPDX-License-Identifier: MPL-2.0 -->
# Installed Linux receiver regression

Build this optional consumer against a trusted Community 1.0.0 install.
Use a native Linux account with a private temporary directory on a filesystem
that supports anonymous temporary files and linking them into a directory.
Run once per static or shared install in separate build trees.

```sh
cmake -S tests/interop/receiver -B build-receiver -DCMAKE_BUILD_TYPE=Release -DASK_PREFIX="$prefix"
cmake --build build-receiver
ctest --test-dir build-receiver --output-on-failure
```

The test uses synthetic inputs. Its process temporarily lowers its own file size
limit to exercise partial writes. Do not run with elevated privileges.
Unsupported storage or permissions fail the test.

The receiver owns the directory and waits for the synchronous producer to
finish authentication and delivery before publishing. Progress counts staged
bytes only. Cancellation competes with publication under one lock and cannot
interrupt a blocked system call or retract a published file. A destination
collision preserves the original. These checks do not cover power loss,
hostile directory changes, Windows or any deployed application.
