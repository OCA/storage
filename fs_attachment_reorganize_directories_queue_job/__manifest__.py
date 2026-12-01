# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "Filesystem Attachment Reorganize Directories Queue Job",
    "summary": "Move the files to their storage's directory depth with queue jobs",
    "version": "18.0.1.0.0",
    "category": "FS Storage",
    "website": "https://github.com/OCA/storage",
    "author": "Camptocamp,Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "development_status": "Beta",
    "installable": True,
    "depends": ["fs_attachment", "queue_job"],
    "data": ["data/queue_job_data.xml"],
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
}
