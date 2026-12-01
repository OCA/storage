# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

# fs_attachment replaced the boolean 'optimizes_directory_path' by the
# selection 'directory_path_depth': enabled meant 2 levels ('2'), disabled flat ('0')


def migrate(cr, version):
    # fallback value stored by server_environment for the managed field
    cr.execute(
        """
        UPDATE fs_storage
        SET server_env_defaults = (
            (server_env_defaults::jsonb - %(old)s)
            || jsonb_build_object(
                'x_directory_path_depth_env_default',
                CASE WHEN (server_env_defaults::jsonb->>%(old)s)::boolean
                    THEN '2' ELSE '0' END
            )
        )::text
        WHERE server_env_defaults::jsonb ? %(old)s
        """,
        {"old": "x_optimizes_directory_path_env_default"},
    )
