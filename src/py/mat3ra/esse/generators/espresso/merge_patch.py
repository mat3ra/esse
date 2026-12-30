"""
JSON Merge Patch (RFC 7386), used to apply hand-maintained overrides to generated schemas:
objects merge recursively, `null` removes a key, and any other value (lists included) replaces.
"""

import copy


def apply_merge_patch(target, patch):
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    result = copy.deepcopy(target) if isinstance(target, dict) else {}
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = apply_merge_patch(result.get(key), value)
    return result
