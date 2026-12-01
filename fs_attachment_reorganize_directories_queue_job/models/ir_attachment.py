# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models
from odoo.tools import SQL


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    @api.model
    def _fs_move_misplaced_files_identity_key(self, storage_code, prefix):
        # We don't use the default identity_exact: it hashes 'limit' too
        # -> 2 jobs with different limits could move the same files
        # => We need to create the identity manually
        return f"ir.attachment._job_fs_move_misplaced_files:{storage_code}:{prefix}"

    @api.model
    def _fs_delay_move_misplaced_files(self, storage_code, prefix, limit=1000):
        # the identity key prevents a second pending job for the same
        # storage and prefix
        return self.with_delay(
            description=(
                f"Move the misplaced files of {storage_code} with checksum {prefix}*"
            ),
            identity_key=self._fs_move_misplaced_files_identity_key(
                storage_code, prefix
            ),
        )._job_fs_move_misplaced_files(storage_code, prefix, limit=limit)

    @api.model
    def _fs_get_misplaced_checksum_prefixes(self):
        """Return the [(storage code, checksum prefix)] of the misplaced files"""
        storages = self.env["fs.storage"].sudo().search([])
        domain = self._get_misplaced_attachments_domain_for_storages(storages)
        # skip_res_field_check: include the attachments of binary fields
        query = self.sudo().with_context(skip_res_field_check=True)._search(domain)
        store_fname = SQL.identifier(self._table, "store_fname")
        checksum = SQL.identifier(self._table, "checksum")
        self.env.cr.execute(
            query.select(
                SQL(
                    # split_part: keeps what is before `://`
                    # left(..., 2): keeps the 2 first characters
                    "DISTINCT split_part(%s, '://', 1), left(%s, 2)",
                    store_fname,
                    checksum,
                )
            )
        )
        return self.env.cr.fetchall()

    @api.model
    def _cron_fs_optimize_directory_path_queue_job(self, limit=1000):
        """Enqueue one job per storage and checksum prefix to move the files

        The storages and prefixes do not overlap: 2 jobs never move the
        same file.
        """
        if self._is_storage_disabled():
            return
        storage_prefixes = self._fs_get_misplaced_checksum_prefixes()
        if not storage_prefixes:
            # nothing left to move: the cron must be reactivated manually
            self.env["ir.cron"]._notify_progress(done=0, remaining=0, deactivate=True)
            return
        # a pair with a pending job is not enqueued twice: same identity key
        for storage_code, prefix in storage_prefixes:
            self._fs_delay_move_misplaced_files(storage_code, prefix, limit=limit)
        # the jobs move the files: the cron runs again at its next call to
        # enqueue the failed jobs again, until no file is left
        self.env["ir.cron"]._notify_progress(done=len(storage_prefixes), remaining=0)

    @api.model
    def _fs_try_lock(self, key):
        """Lock the key until the end of the transaction, without waiting

        :return: False when another transaction holds the lock
        """
        self.env.cr.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s))", (key,))
        return self.env.cr.fetchone()[0]

    @api.model
    def _job_fs_move_misplaced_files(self, storage_code, prefix, limit=1000):
        """Move a batch of the misplaced files of a storage with checksum
        starting by prefix

        The job enqueues itself again while files remain: each batch is
        committed in its own job instead of one long transaction.
        """
        if self._is_storage_disabled():
            return
        # the identity key ignores the started jobs: without the lock, 2 jobs
        # could move the same files in parallel
        key = self._fs_move_misplaced_files_identity_key(storage_code, prefix)
        if not self._fs_try_lock(key):
            # the job holding the lock enqueues itself again if files remain
            return "Another job moves these files"
        done, remaining = self._fs_move_misplaced_files(
            extra_domain=[
                ("store_fname", "=like", f"{storage_code}://%"),
                ("checksum", "=like", f"{prefix}%"),
            ],
            limit=limit,
        )
        if remaining:
            self._fs_delay_move_misplaced_files(storage_code, prefix, limit=limit)
        return f"{done} files moved, {remaining} files remaining"
