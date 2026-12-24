# Local Qt-compatible runtime

Built on December 14, 2026 from upstream Quickshell `v0.3.2`, commit `4f508be500dea6e5732cc3d50382a0048b17e7b1`, from the GitHub `quickshell-mirror/quickshell` repository.

Installed runtime: `~/.local/opt/quickshell-0.3.2-qt6.12.1/bin/quickshell`.
User command symlinks: `~/.local/bin/qs` and `~/.local/bin/quickshell`.
The service uses `~/.local/bin/qs`, which points to this build here. Fresh installs can use the Arch package through the same path.

The old `/usr/bin/qs` and `/usr/bin/quickshell` package files were not overwritten. Explicitly running those still uses the distribution build and may produce its old mismatch warning. The active rice uses the matching local rebuild.

## Build
The CMake build compiled against the installed Qt 6.12.1 headers/libraries, with Release optimization, Jemalloc and crash handling retained. Only unused screencopy, X11 and i3 integrations were disabled. All features used by this rice are enabled.

Build tools were extracted from cached Arch packages into `~/.jcode/scratch/quickshell-toolroot`, not installed system-wide. The matching Qt ShaderTools 6.12.1 cache was used. CLI11 v2.5.0 was fetched from its upstream CLIUtils repository and installed only into the isolated toolroot. Runtime does not require this scratch toolroot or a custom LD_LIBRARY_PATH.

Source and build logs remain under `~/.jcode/scratch/quickshell-qt6121` and `~/.jcode/scratch/quickshell-build.log`.

Configuration flags, in addition to the build's saved CMakeCache:
```sh
cmake -S SOURCE -B BUILD -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/.local/opt/quickshell-0.3.2-qt6.12.1" \
  -DCMAKE_PREFIX_PATH="$HOME/.jcode/scratch/quickshell-toolroot/usr" \
  -DQt6ShaderTools_DIR="$HOME/.jcode/scratch/quickshell-toolroot/usr/lib/cmake/Qt6ShaderTools" \
  -DQt6ShaderToolsTools_DIR="$HOME/.jcode/scratch/quickshell-toolroot/usr/lib/cmake/Qt6ShaderToolsTools" \
  -DINSTALL_QML_PREFIX=lib/qt6/qml \
  -DDISTRIBUTOR='Local Qt 6.12.1 rebuild' \
  -DSCREENCOPY=OFF -DX11=OFF -DI3=OFF
nice -n 10 cmake --build BUILD --parallel 2
cmake --install BUILD
```

Rebuild again after a Qt update. This is a manually maintained local runtime, not a pacman-managed replacement. No system Qt downgrade, partial upgrade, package replacement, or global warning suppression was used. `BUILD.md` in upstream source explains why private Qt APIs require a matching rebuild.

## Verification
The service main executable resolves to the local prefix. Fresh logs show successful configuration load with no Qt mismatch warning. Native workspace, clock, audio, battery and network readings work on both displays.

## Shell memory settings

The user service sets `MALLOC_CONF=thp:never,narenas:2` for the local jemalloc build. The [jemalloc options](https://jemalloc.net/jemalloc.3.html#opt.thp) apply to the service and any child processes using jemalloc. System memory settings are unchanged.

An offscreen software-rendered test with the installed binary alternated CalendarView and PowerMenu for 30 open/close cycles. Across three runs per configuration, median PSS after closing fell from 43.19 MiB to 37.47 MiB. These figures cover the test window only. Compare the live desktop with the same displays, popup state and workload. The service's cgroup memory includes file cache and differs from PSS.

To revert this tuning, remove the `Environment=MALLOC_CONF=...` line from `~/.config/systemd/user/minimal-shell.service`. Run `systemctl --user daemon-reload` followed by `systemctl --user restart minimal-shell.service` when ready. Restarting clears in-memory notification history and resets Caffeine.

## Runtime rollback
Stop the service and change its ExecStart back to `/usr/bin/qs -c minimal --no-duplicate --no-color`, then daemon-reload and restart. This restores the old distribution runtime, including its known Qt mismatch. Remove user symlinks only if they still target the local runtime. The QML configuration remains independent of this runtime choice.
