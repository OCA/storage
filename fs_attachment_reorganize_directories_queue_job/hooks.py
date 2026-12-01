# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

CRON_XMLID = "fs_attachment.ir_cron_fs_optimize_directory_path"
CRON_CODE = "model._cron_fs_optimize_directory_path()"
QUEUE_JOB_CRON_CODE = "model._cron_fs_optimize_directory_path_queue_job()"


def _set_cron_code(env, code):
    cron = env.ref(CRON_XMLID, raise_if_not_found=False)
    if cron:
        cron.code = code


def post_init_hook(env):
    """The scheduled action enqueues the jobs instead of moving the files"""
    _set_cron_code(env, QUEUE_JOB_CRON_CODE)


def uninstall_hook(env):
    _set_cron_code(env, CRON_CODE)
