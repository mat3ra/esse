import unittest

from mat3ra.esse.generators.espresso.merge_patch import apply_merge_patch


class TestMergePatch(unittest.TestCase):
    def test_merges_objects_replaces_lists_and_deletes_nulls(self):
        target = {"properties": {"a": {"type": "number", "default": 1}, "b": {}}, "required": ["a", "b"]}
        patch = {"properties": {"a": {"default": 2}, "b": None}, "required": ["a"]}
        self.assertEqual(
            apply_merge_patch(target, patch),
            {"properties": {"a": {"type": "number", "default": 2}}, "required": ["a"]},
        )

    def test_does_not_modify_the_target(self):
        target = {"a": {"b": 1}}
        apply_merge_patch(target, {"a": {"b": 2}})
        self.assertEqual(target, {"a": {"b": 1}})
