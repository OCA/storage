# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class FsStorage(models.Model):
    _inherit = "fs.storage"

    def action_fix_empty_checksum(self):
        self.env["ir.attachment"]._fs_fix_empty_checksum(self)
