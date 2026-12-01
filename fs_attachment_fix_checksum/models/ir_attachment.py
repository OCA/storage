# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import hashlib
import os
import re

from odoo import api, models
from odoo.osv.expression import AND, OR


def is_checksum_format(value):
    """Return whether the value has the format of an attachment checksum

    The checksum of an attachment is a SHA-1 in hexadecimal. Only the format
    is checked, not that it matches the content of a file.
    """
    return bool(re.fullmatch(r"[0-9a-f]{40}", value or ""))


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    @api.model
    def _fs_fix_empty_checksum(self, storages):
        """Fill the empty checksum of the attachments stored in the storages

        Files without checksum are ignored when moving files to another
        depth. The checksum becomes the filename when it has the format of
        a checksum, else the SHA-1 of the filename: the file is not read.
        """
        domain = AND(
            [
                OR([[("store_fname", "=like", f"{s.code}://%")] for s in storages]),
                [("checksum", "=", False)],
            ]
        )
        # skip_res_field_check: include the attachments of binary fields
        attachments = self.sudo().with_context(skip_res_field_check=True).search(domain)
        for store_fname, file_attachments in attachments.grouped("store_fname").items():
            filename = os.path.basename(store_fname.partition("://")[2])
            if is_checksum_format(filename):
                checksum = filename
            else:
                checksum = hashlib.sha1(filename.encode()).hexdigest()
            # the base write drops 'checksum': write the field directly
            self._fields["checksum"].write(file_attachments, checksum)
        return attachments

    @api.model
    def _cron_fs_fix_empty_checksum(self):
        if self._is_storage_disabled():
            return
        self._fs_fix_empty_checksum(self.env["fs.storage"].sudo().search([]))
