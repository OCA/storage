After changing the directory path depth of a storage, activate the scheduled
action "Filesystem Storage: move files to optimized directories".

Each run enqueues one job per checksum prefix ('00' to 'ff'), except for the
prefixes with a job pending or in progress. A job moves a batch of files and
enqueues itself again while files remain for its prefix. The scheduled action
deactivates itself once no file is left to move. A failed job is enqueued
again by the next run of the scheduled action.

Uninstalling the module restores the scheduled action moving the files itself.
