# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tools.sql import column_exists, create_column

# the former boolean 'optimizes_directory_path' meant 2 levels of directories:
# enabled becomes '2', disabled becomes '0' (flat)


def migrate(cr, version):
    # no column when the field is managed by server_environment
    if column_exists(cr, "fs_storage", "optimizes_directory_path"):
        create_column(cr, "fs_storage", "directory_path_depth", "varchar")
        cr.execute(
            """
            UPDATE fs_storage
            SET directory_path_depth = CASE WHEN optimizes_directory_path
                THEN '2' ELSE '0' END
            """
        )
