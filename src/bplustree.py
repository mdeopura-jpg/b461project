"""
Project: B461-Database Concepts - Summer 2026
Author: [Student Name]
Role: Student Starter Code

Students are expected to complete the TODO sections in this file.
Do not modify protected sections marked as [INSTRUCTOR ONLY].
"""

"""Simplified B+ tree for the student starter."""

import json
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field

try:
    from .buffer_pool_manager import BufferPoolManager
    from .config import BPLUS_ORDER
except ImportError:
    from buffer_pool_manager import BufferPoolManager
    from config import BPLUS_ORDER


@dataclass
class BPlusTreeNode:
    page_id: int
    is_leaf: bool
    keys: list[int] = field(default_factory=list)
    values: list[int] = field(default_factory=list)
    children: list[int] = field(default_factory=list)
    next_leaf: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "page_id": self.page_id,
            "is_leaf": self.is_leaf,
            "keys": self.keys,
            "values": self.values,
            "children": self.children,
            "next_leaf": self.next_leaf,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "BPlusTreeNode":
        return cls(
            page_id=int(payload["page_id"]),
            is_leaf=bool(payload["is_leaf"]),
            keys=[int(value) for value in payload.get("keys", [])],
            values=[int(value) for value in payload.get("values", [])],
            children=[int(value) for value in payload.get("children", [])],
            next_leaf=payload.get("next_leaf"),
        )


# ================================
# [STUDENT TODO] IMPLEMENT BELOW
# ================================
class BPlusTree:
    def __init__(
        self,
        buffer_pool_manager: BufferPoolManager,
        order: int = BPLUS_ORDER,
    ) -> None:
        if order < 3:
            raise ValueError("B+ tree order must be at least 3.")

        self.buffer_pool_manager = buffer_pool_manager
        self.order = order
        root = self._allocate_node(is_leaf=True)
        self.root_page_id = root.page_id

    def _serialize(self, node: BPlusTreeNode) -> bytes:
        encoded = json.dumps(node.to_dict(), separators=(",", ":")).encode("utf-8")
        if len(encoded) > self.buffer_pool_manager.disk_manager.page_size:
            raise ValueError("Serialized B+ tree node does not fit in one page.")
        return encoded

    def _allocate_node(self, is_leaf: bool) -> BPlusTreeNode:
        page = self.buffer_pool_manager.new_page()
        node = BPlusTreeNode(page_id=page.page_id, is_leaf=is_leaf)
        self._write_node(node)
        self.buffer_pool_manager.unpin_page(node.page_id)
        return node

    def _read_node(self, page_id: int) -> BPlusTreeNode:
        page = self.buffer_pool_manager.fetch_page(page_id)
        raw = bytes(page.data).rstrip(b"\x00")
        node = BPlusTreeNode.from_dict(json.loads(raw.decode("utf-8")))
        self.buffer_pool_manager.unpin_page(page_id)
        return node

    def _write_node(self, node: BPlusTreeNode) -> None:
        page = self.buffer_pool_manager.fetch_page(node.page_id)
        payload = self._serialize(node)
        page.data[:] = b"\x00" * len(page.data)
        page.data[: len(payload)] = payload
        self.buffer_pool_manager.unpin_page(node.page_id, is_dirty=True)

    def _find_leaf_page(self, key: int) -> int:
        # [STUDENT TODO] Traverse internal nodes until you reach the target leaf.
        #raise NotImplementedError("Students should implement leaf traversal.")
        current_page_id = self.root_page_id
        while True:
            node = self._read_node(current_page_id)
            #if leaf, stop
            if node.is_leaf:
                return current_page_id
            #choose correct child
            idx = 0
            while idx < len(node.keys) and key >= node.keys[idx]:
                idx += 1
            current_page_id = node.children[idx]

    def insert(self, key: int, value: int) -> None:
        # [STUDENT TODO] Insert the key/value pair into the correct leaf, split
        # overflowing nodes, and update the root if needed.
        #raise NotImplementedError("Students should implement insert.")
        result = self._insert_recursive(self.root_page_id, key, value)
        if result is not None:
            promoted_key, new_page = result
            new_root = self._allocate_node(is_leaf=False)
            new_root.keys = [promoted_key]
            new_root.children = [self.root_page_id, new_page]
            self.root_page_id = new_root.page_id
            self._write_node(new_root)

    def _insert_recursive(self, page_id: int, key: int, value: int) -> tuple[int, int] | None:
        # [STUDENT TODO] Use recursion to bubble split information back up the tree.
        #raise NotImplementedError("Students should implement recursive insert.")
        node = self._read_node(page_id)
        if node.is_leaf:
            self._insert_into_leaf(node, key, value)
            self._write_node(node)
            if len(node.keys) > self.order - 1:
                return self._split_leaf(node)
            return None
        idx = 0
        while idx < len(node.keys) and key >= node.keys[idx]:
            idx += 1
        result = self._insert_recursive(node.children[idx], key, value)
        if result is None:
            return None
        promoted_key, new_child_page = result
        insert_idx = 0
        while insert_idx < len(node.keys) and node.keys[insert_idx] < promoted_key:
            insert_idx += 1
        node.keys.insert(insert_idx, promoted_key)
        node.children.insert(insert_idx + 1, new_child_page)
        self._write_node(node)
        if len(node.keys) > self.order - 1:
            return self._split_internal(node)
        return None

    def _insert_into_leaf(
        self,
        node: BPlusTreeNode,
        key: int,
        value: int,
    ) -> tuple[int, int] | None:
        # [STUDENT TODO] Keep keys sorted within each leaf and define the
        # duplicate-key policy.
        #raise NotImplementedError("Students should implement leaf insertion.")
        i = 0
        while i < len(node.keys) and node.keys[i] < key:
            i += 1
        node.keys.insert(i, key)
        node.values.insert(i, value)
        return None

    def _insert_into_internal(
        self,
        node: BPlusTreeNode,
        key: int,
        value: int,
    ) -> tuple[int, int] | None:
        # [STUDENT TODO] Route insertion through the right child and handle a
        # child split by inserting a promoted separator key.
        #raise NotImplementedError("Students should implement internal insertion.")
        i = 0
        while i < len(node.keys) and key >= node.keys[i]:
            i += 1
        child_page = node.children[i]
        child = self._read_node(child_page)
        res = self._insert_into_leaf(child, key, value) if child.is_leaf else self._insert_into_internal(child, key, value)
        if res is None:
            return None
        sep_key, new_child_page = res
        node.keys.insert(i, sep_key)
        node.children.insert(i + 1, new_child_page)
        self._write_node(node)
        if len(node.keys) > self.order:
            return self._split_internal(node)
        return None

    def _split_leaf(self, node: BPlusTreeNode) -> tuple[int, int]:
        # [STUDENT TODO] Split an overflowing leaf and maintain the leaf links.
        #raise NotImplementedError("Students should implement leaf splitting.")
        mid = len(node.keys) // 2
        new_leaf = self._allocate_node(is_leaf=True)
        new_leaf.keys = node.keys[mid:]
        new_leaf.values = node.values[mid:]
        node.keys = node.keys[:mid]
        node.values = node.values[:mid]
        new_leaf.next_leaf = node.next_leaf
        node.next_leaf = new_leaf.page_id
        self._write_node(node)
        self._write_node(new_leaf)
        return new_leaf.keys[0], new_leaf.page_id

    def _split_internal(self, node: BPlusTreeNode) -> tuple[int, int]:
        # [STUDENT TODO] Split an overflowing internal node and return the
        # promoted separator key.
        #raise NotImplementedError("Students should implement internal splitting.")
        mid = len(node.keys) // 2
        promoted_key = node.keys[mid]
        new_node = self._allocate_node(is_leaf=False)
        new_node.keys = node.keys[mid + 1:]
        new_node.children = node.children[mid + 1:]
        node.keys = node.keys[:mid]
        node.children = node.children[:mid + 1]
        self._write_node(node)
        self._write_node(new_node)
        return promoted_key, new_node.page_id

    def search(self, key: int) -> int | None:
        # [STUDENT TODO] Use the leaf traversal helper and scan the leaf for an
        # exact-match lookup.
        #raise NotImplementedError("Students should implement search.")
        leaf_page_id = self._find_leaf_page(key)
        leaf = self._read_node(leaf_page_id)
        for i, k in enumerate(leaf.keys):
            if k == key:
                return leaf.values[i]
        return None

    def range_search(self, start_key: int, end_key: int) -> list[tuple[int, int]]:
        # [STUDENT TODO] Walk the linked leaf pages to support range queries.
        #raise NotImplementedError("Students should implement range_search.")
        leaf_page_id = self._find_leaf_page(start_key)
        result = []
        while leaf_page_id is not None:
            leaf = self._read_node(leaf_page_id)
            for i, key in enumerate(leaf.keys):
                if start_key <= key <= end_key:
                    result.append((key, leaf.values[i]))
                elif key > end_key:
                    return result
            leaf_page_id = leaf.next_leaf
        return result


__all__ = ["BPlusTreeNode", "BPlusTree"]
