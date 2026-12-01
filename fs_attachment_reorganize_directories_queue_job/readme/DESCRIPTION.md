Move the files of `fs_attachment` to the directory depth of their storage
with queue jobs instead of the scheduled action.

The scheduled action "Filesystem Storage: move files to optimized
directories" enqueues one job per 2 first characters of the checksum ('00'
to 'ff') instead of moving the files itself. The jobs never move the same
file and run in parallel on the `root.fs_optimize_directory_path` channel.
