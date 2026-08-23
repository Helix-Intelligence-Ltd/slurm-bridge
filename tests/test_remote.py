import unittest

from slurm_bridge.remote import remote_path_expr


class RemotePathTests(unittest.TestCase):
    def test_quotes_literal_path(self) -> None:
        self.assertEqual(remote_path_expr("/tmp/slurm bridge"), "'/tmp/slurm bridge'")

    def test_allows_simple_remote_env_var(self) -> None:
        self.assertEqual(remote_path_expr("$SCRATCHDIR/slurm-bridge"), '"$SCRATCHDIR/slurm-bridge"')

    def test_allows_braced_remote_env_var(self) -> None:
        self.assertEqual(remote_path_expr("${SCRATCHDIR}/slurm-bridge"), '"${SCRATCHDIR}/slurm-bridge"')

    def test_rejects_command_substitution(self) -> None:
        with self.assertRaises(ValueError):
            remote_path_expr("$(touch bad)/slurm-bridge")


if __name__ == "__main__":
    unittest.main()
