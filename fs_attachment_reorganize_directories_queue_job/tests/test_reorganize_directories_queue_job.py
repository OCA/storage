# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import hashlib
from itertools import count

from odoo.addons.fs_attachment.tests.common import TestFSAttachmentCommon
from odoo.addons.queue_job.tests.common import trap_jobs


class TestFSAttachmentQueueJob(TestFSAttachmentCommon):
    def _content_with_prefix(self, prefix, seed=""):
        """Return a content whose checksum starts by prefix"""
        for i in count():
            content = f"{seed} {prefix} {i}".encode()
            if hashlib.sha1(content).hexdigest().startswith(prefix):
                return content

    def _create_root_attachment(self, content):
        attachment = (
            self.env["ir.attachment"]
            .with_context(storage_location=self.temp_backend.code)
            .create({"name": "test.txt", "raw": content})
        )
        self.assertNotIn("/", attachment.store_fname.partition("://")[2])
        return attachment

    def _optimized_store_fname(self, attachment, store_fname):
        checksum = attachment.checksum
        path = store_fname.partition("://")[2]
        return f"tmp_dir://{checksum[:2]}/{checksum[2:4]}/{path}"

    def _identity_key(self, prefix, storage_code="tmp_dir"):
        return self.env["ir.attachment"]._fs_move_misplaced_files_identity_key(
            storage_code, prefix
        )

    def test_cron_code(self):
        cron = self.env.ref("fs_attachment.ir_cron_fs_optimize_directory_path")
        self.assertEqual(
            cron.code, "model._cron_fs_optimize_directory_path_queue_job()"
        )

    def test_cron_enqueues_one_job_per_misplaced_prefix(self):
        attachment_de = self._create_root_attachment(self._content_with_prefix("de"))
        self._create_root_attachment(self._content_with_prefix("ad"))
        store_fname = attachment_de.store_fname
        self.temp_backend.directory_path_depth = "2"
        attachment_model = self.env["ir.attachment"]
        with trap_jobs() as trap:
            attachment_model._cron_fs_optimize_directory_path_queue_job(limit=10)
            # only the prefixes of the misplaced files
            trap.assert_jobs_count(2)
            for prefix in ("de", "ad"):
                trap.assert_enqueued_job(
                    attachment_model._job_fs_move_misplaced_files,
                    args=("tmp_dir", prefix),
                    kwargs={"limit": 10},
                    properties={"identity_key": self._identity_key(prefix)},
                )
        # the cron does not move the files itself
        self.assertEqual(attachment_de.store_fname, store_fname)

    def test_cron_no_duplicate_job(self):
        self._create_root_attachment(self._content_with_prefix("de"))
        self._create_root_attachment(self._content_with_prefix("ad"))
        self.temp_backend.directory_path_depth = "2"
        attachment_model = self.env["ir.attachment"]
        job_model = self.env["queue.job"]
        domain = [("method_name", "=", "_job_fs_move_misplaced_files")]
        attachment_model._cron_fs_optimize_directory_path_queue_job()
        jobs = job_model.search(domain)
        self.assertEqual(len(jobs), 2)

        # a pending job is deduplicated by its identity key
        attachment_model._cron_fs_optimize_directory_path_queue_job()
        self.assertEqual(job_model.search(domain), jobs)

        # the prefix of a failed job is enqueued again
        failed = jobs.filtered(lambda j: j.identity_key == self._identity_key("de"))
        failed.state = "failed"
        attachment_model._cron_fs_optimize_directory_path_queue_job()
        new_job = job_model.search(domain) - jobs
        self.assertEqual(new_job.identity_key, self._identity_key("de"))

    def test_job_skipped_when_locked(self):
        attachment = self._create_root_attachment(self._content_with_prefix("de"))
        store_fname = attachment.store_fname
        self.temp_backend.directory_path_depth = "2"
        attachment_model = self.env["ir.attachment"]
        key = self._identity_key("de")

        # another transaction holds the lock of the storage and prefix
        with self.env.registry.cursor() as other_cr:
            other_cr.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s))", (key,))
            self.assertTrue(other_cr.fetchone()[0])
            with trap_jobs() as trap:
                attachment_model._job_fs_move_misplaced_files("tmp_dir", "de")
                trap.assert_jobs_count(0)
        self.assertEqual(attachment.store_fname, store_fname)

    def test_cron_deactivates_when_nothing_to_move(self):
        self._create_root_attachment(b"nothing to move")
        cron = self.env.ref("fs_attachment.ir_cron_fs_optimize_directory_path")
        progress = self.env["ir.cron.progress"].create({"cron_id": cron.id})
        with trap_jobs() as trap:
            self.env["ir.attachment"].with_context(
                ir_cron_progress_id=progress.id
            )._cron_fs_optimize_directory_path_queue_job()
            trap.assert_jobs_count(0)
        self.assertTrue(progress.deactivate)

    def test_job_moves_only_its_prefix(self):
        attachment_de = self._create_root_attachment(self._content_with_prefix("de"))
        attachment_ad = self._create_root_attachment(self._content_with_prefix("ad"))
        store_fname_de = attachment_de.store_fname
        store_fname_ad = attachment_ad.store_fname
        self.temp_backend.directory_path_depth = "2"

        with trap_jobs() as trap:
            self.env["ir.attachment"]._job_fs_move_misplaced_files("tmp_dir", "de")
            # nothing remains for the prefix: the job is not enqueued again
            trap.assert_jobs_count(0)
        self.assertEqual(
            attachment_de.store_fname,
            self._optimized_store_fname(attachment_de, store_fname_de),
        )
        self.assertEqual(attachment_ad.store_fname, store_fname_ad)

    def test_job_moves_only_its_storage(self):
        attachment = self._create_root_attachment(self._content_with_prefix("de"))
        store_fname = attachment.store_fname
        self.temp_backend.directory_path_depth = "2"

        with trap_jobs():
            self.env["ir.attachment"]._job_fs_move_misplaced_files("tmp_opt", "de")
        self.assertEqual(attachment.store_fname, store_fname)

    def test_job_enqueued_again_while_files_remain(self):
        content_1 = self._content_with_prefix("de")
        content_2 = self._content_with_prefix("de", seed="second")
        attachment_1 = self._create_root_attachment(content_1)
        attachment_2 = self._create_root_attachment(content_2)
        store_fnames = attachment_1.store_fname, attachment_2.store_fname
        self.temp_backend.directory_path_depth = "2"
        attachment_model = self.env["ir.attachment"]

        with trap_jobs() as trap:
            attachment_model._job_fs_move_misplaced_files("tmp_dir", "de", limit=1)
            trap.assert_jobs_count(1)
            trap.assert_enqueued_job(
                attachment_model._job_fs_move_misplaced_files,
                args=("tmp_dir", "de"),
                kwargs={"limit": 1},
                properties={"identity_key": self._identity_key("de")},
            )
            trap.perform_enqueued_jobs()
            trap.assert_jobs_count(0)
        for attachment, store_fname in zip(
            (attachment_1, attachment_2), store_fnames, strict=True
        ):
            self.assertEqual(
                attachment.store_fname,
                self._optimized_store_fname(attachment, store_fname),
            )
