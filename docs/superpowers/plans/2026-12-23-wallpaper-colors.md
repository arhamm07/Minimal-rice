# Wallpaper colors implementation plan

Use native execution in a separate worktree. The integrations share one palette and one apply operation.

1. [x] Write tests in tests/test_palette.py for readable accents, gray images, invalid input, cache invalidation and no extraction on login. Implement thumbnail sampling and caching in scripts/palette.py using the existing ImageMagick install.
2. [x] Test rendering and restoring the ten installed theme files in a temporary home. Keep the repo’s config/ files as Sage templates. Protect local edits, use atomic writes and roll back failed changes. Check black text on bright selections.
3. [x] Update scripts/wallpaper.py and WallpaperPicker.qml for Wallpaper and Sage modes. Connect the shared shell palette to saved colors. Test backend failure, live palette updates and same-image reapplication.
4. [x] Run the existing tests, validate generated configs, check the picker and document usage in README.md. Apply to the current wallpaper and verify the live shell and compositor. Leave changes uncommitted.

Review the cache, invalid input, selection contrast, partial writes and restart behavior. Do not restart user applications.
