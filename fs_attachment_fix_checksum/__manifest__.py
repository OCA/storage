# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "Filesystem Attachment Fix Checksum",
    "summary": "Fill the empty checksum of the attachments stored in fs storages",
    "version": "18.0.1.0.0",
    "category": "FS Storage",
    "website": "https://github.com/OCA/storage",
    "author": "Camptocamp,Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "development_status": "Beta",
    "installable": True,
    "depends": ["fs_attachment"],
    "data": [
        "data/ir_cron.xml",
        "views/fs_storage.xml",
    ],
}
