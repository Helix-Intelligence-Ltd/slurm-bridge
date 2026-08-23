import unittest

from slurm_bridge.cli import extract_job_id


class CliTests(unittest.TestCase):
    def test_extract_job_id_from_parsable_sbatch(self) -> None:
        self.assertEqual(extract_job_id("123456\n"), "123456")

    def test_extract_job_id_from_array_job(self) -> None:
        self.assertEqual(extract_job_id("123456_7\n"), "123456_7")

    def test_extract_job_id_from_cluster_suffix(self) -> None:
        self.assertEqual(extract_job_id("123456;cluster\n"), "123456")

    def test_extract_job_id_returns_none_for_empty_output(self) -> None:
        self.assertIsNone(extract_job_id(""))


if __name__ == "__main__":
    unittest.main()
