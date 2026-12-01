# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import hashlib

from odoo.addons.fs_attachment.tests.common import TestFSAttachmentCommon

from ..models.ir_attachment import is_checksum_format


class TestFixChecksum(TestFSAttachmentCommon):
    def _create_root_attachment(self, content, name="test.txt"):
        attachment = (
            self.env["ir.attachment"]
            .with_context(storage_location=self.temp_backend.code)
            .create({"name": name, "raw": content})
        )
        self.assertNotIn("/", attachment.store_fname.partition("://")[2])
        return attachment

    def _clear_checksum(self, attachment):
        self.env.cr.execute(
            "UPDATE ir_attachment SET checksum = NULL WHERE id = %s",
            (attachment.id,),
        )
        attachment.invalidate_recordset(["checksum"])

    def test_is_checksum_format(self):
        checksum = hashlib.sha1(b"content").hexdigest()
        self.assertTrue(is_checksum_format(checksum))
        self.assertFalse(is_checksum_format(checksum.upper()))
        self.assertFalse(is_checksum_format(checksum[:-1]))
        self.assertFalse(is_checksum_format("test-1-0.txt"))
        self.assertFalse(is_checksum_format(None))

    def test_fix_empty_checksum_uses_checksum_filename(self):
        self.temp_backend.use_filename_obfuscation = True
        attachment = self._create_root_attachment(b"obfuscated")
        filename = attachment.store_fname.partition("://")[2]
        self._clear_checksum(attachment)

        self.temp_backend.action_fix_empty_checksum()
        self.assertEqual(attachment.checksum, filename)

    def test_fix_empty_checksum_hashes_filename(self):
        attachment = self._create_root_attachment(b"readable name")
        filename = attachment.store_fname.partition("://")[2]
        self.assertFalse(is_checksum_format(filename))
        self._clear_checksum(attachment)

        self.temp_backend.action_fix_empty_checksum()
        self.assertEqual(
            attachment.checksum, hashlib.sha1(filename.encode()).hexdigest()
        )
