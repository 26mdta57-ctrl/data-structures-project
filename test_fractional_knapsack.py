import unittest

from structures import (
    RescueBinaryTree,
    RescueHistoryLinkedList,
    RescueRequest,
    RescueRequestBST,
    evaluate_expression,
    fractional_knapsack,
    knapsack_optimize,
    linear_search_by_id,
    merge_sort,
    quick_sort,
)


class FractionalKnapsackTests(unittest.TestCase):
    def test_classic_example_returns_240(self):
        items = [(60, 10), (100, 20), (120, 30)]

        chosen, total_value, steps = fractional_knapsack(items, 50)

        self.assertEqual(total_value, 240)
        self.assertEqual([record["fraction"] for record in chosen], [1, 1, 2 / 3])
        self.assertEqual(len(steps), 3)

    def test_fractional_knapsack_reports_item_progress(self):
        progress = []

        fractional_knapsack(
            [(60, 10), (100, 20)],
            15,
            progress_callback=lambda completed, total: progress.append((completed, total)),
        )

        self.assertEqual(progress, [(1, 2), (2, 2)])

    def test_empty_input(self):
        self.assertEqual(fractional_knapsack([], 10), ([], 0.0, []))

    def test_zero_capacity(self):
        chosen, total_value, steps = fractional_knapsack([(10, 2)], 0)

        self.assertEqual(chosen, [])
        self.assertEqual(total_value, 0)
        self.assertEqual(steps[0]["Fraction Taken"], 0)

    def test_zero_cost_item_is_fully_selected(self):
        chosen, total_value, _ = fractional_knapsack([(5, 0), (10, 2)], 0)

        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["fraction"], 1)
        self.assertEqual(total_value, 5)


class RescueRequestBSTTests(unittest.TestCase):
    def make_request(self, req_id):
        return RescueRequest(req_id, req_id, "Location", "Other", "Low", "", "now")

    def test_insert_search_and_inorder(self):
        tree = RescueRequestBST()
        for req_id in ["REQ-20", "REQ-10", "REQ-30", "REQ-25"]:
            tree.insert(self.make_request(req_id))

        self.assertEqual(tree.search("REQ-25").req_id, "REQ-25")
        self.assertIsNone(tree.search("REQ-99"))
        self.assertEqual(
            [request.req_id for request in tree.to_list()],
            ["REQ-10", "REQ-20", "REQ-25", "REQ-30"],
        )
        self.assertEqual(len(tree), 4)

    def test_duplicate_id_replaces_without_growing_tree(self):
        tree = RescueRequestBST()
        original = self.make_request("REQ-1")
        replacement = self.make_request("REQ-1")
        tree.insert(original)
        tree.insert(replacement)

        self.assertIs(tree.search("REQ-1"), replacement)
        self.assertEqual(len(tree), 1)


class RescueHistoryLinkedListTests(unittest.TestCase):
    def make_request(self, req_id):
        return RescueRequest(req_id, req_id, "Location", "Other", "Low", "", "now")

    def test_prepend_append_find_and_remove(self):
        history = RescueHistoryLinkedList()
        first = self.make_request("REQ-1")
        middle = self.make_request("REQ-2")
        last = self.make_request("REQ-3")

        history.append(middle)
        history.prepend(first)
        history.append(last)

        self.assertEqual(
            [request.req_id for request in history.to_list()],
            ["REQ-1", "REQ-2", "REQ-3"],
        )
        self.assertIs(history.find_by_id("REQ-2"), middle)
        self.assertIsNone(history.find_by_id("REQ-99"))
        self.assertTrue(history.remove_by_id("REQ-1"))
        self.assertTrue(history.remove_by_id("REQ-3"))
        self.assertFalse(history.remove_by_id("REQ-99"))
        self.assertEqual([request.req_id for request in history.to_list()], ["REQ-2"])
        self.assertEqual(len(history), 1)

    def test_remove_last_node_resets_head_and_tail(self):
        history = RescueHistoryLinkedList()
        history.append(self.make_request("REQ-1"))

        self.assertTrue(history.remove_by_id("REQ-1"))
        self.assertEqual(len(history), 0)
        self.assertEqual(history.to_list(), [])
        self.assertIsNone(history.head)
        self.assertIsNone(history.tail)


class RescueBinaryTreeTests(unittest.TestCase):
    def test_standard_traversals(self):
        tree = RescueBinaryTree()
        for value in ["A", "B", "C", "D", "E", "F", "G"]:
            tree.insert_level_order(value)

        self.assertEqual(tree.inorder(), ["D", "B", "E", "A", "F", "C", "G"])
        self.assertEqual(tree.preorder(), ["A", "B", "D", "E", "C", "F", "G"])
        self.assertEqual(tree.postorder(), ["D", "E", "B", "F", "G", "C", "A"])
        self.assertEqual(tree.level_order(), ["A", "B", "C", "D", "E", "F", "G"])
        self.assertEqual(len(tree), 7)

    def test_empty_tree_traversals(self):
        tree = RescueBinaryTree()

        self.assertEqual(tree.inorder(), [])
        self.assertEqual(tree.preorder(), [])
        self.assertEqual(tree.postorder(), [])
        self.assertEqual(tree.level_order(), [])


class LinearSearchTests(unittest.TestCase):
    def make_request(self, req_id):
        return RescueRequest(req_id, req_id, "Location", "Other", "Low", "", "now")

    def test_finds_matching_request_without_sorting(self):
        requests = [
            self.make_request("REQ-30"),
            self.make_request("REQ-10"),
            self.make_request("REQ-20"),
        ]

        self.assertIs(linear_search_by_id(requests, "REQ-10"), requests[1])
        self.assertIsNone(linear_search_by_id(requests, "REQ-99"))
        self.assertIsNone(linear_search_by_id([], "REQ-10"))


class StackExpressionTests(unittest.TestCase):
    def test_discount_expression(self):
        postfix, result = evaluate_expression("100 * (1 - 0.15)")

        self.assertEqual(postfix, ["100", "1", "0.15", "-", "*"])
        self.assertEqual(result, 85)

    def test_operator_precedence_and_unary_signs(self):
        self.assertEqual(evaluate_expression("-2^2")[1], -4)
        self.assertEqual(evaluate_expression("2^-2")[1], 0.25)
        self.assertEqual(evaluate_expression("2^3^2")[1], 512)

    def test_invalid_expression_and_division_by_zero(self):
        with self.assertRaises(ValueError):
            evaluate_expression("2 + )")
        with self.assertRaises(ValueError):
            evaluate_expression("10 / (3 - 3)")


class SortingTests(unittest.TestCase):
    def test_merge_and_quick_sort_handle_duplicates(self):
        records = [(3, "c"), (1, "a"), (2, "b"), (1, "d")]
        original = records[:]
        sort_key = lambda record: record[0]

        expected = [(1, "a"), (1, "d"), (2, "b"), (3, "c")]
        self.assertEqual(merge_sort(records, sort_key), expected)
        quick_sorted = quick_sort(records, sort_key)
        self.assertEqual([record[0] for record in quick_sorted], [1, 1, 2, 3])
        self.assertCountEqual(quick_sorted, records)
        self.assertEqual(records, original)

    def test_knapsack_reports_request_progress(self):
        requests = [
            RescueRequest(f"REQ-{index}", "Name", "Location", "Other", "Low", "", "now")
            for index in range(2)
        ]
        progress = []

        knapsack_optimize(
            requests,
            2,
            progress_callback=lambda completed, total: progress.append((completed, total)),
        )

        self.assertEqual(progress, [(1, 2), (2, 2)])

    def test_quick_sort_handles_empty_single_and_sorted_inputs(self):
        self.assertEqual(quick_sort([], lambda value: value), [])
        self.assertEqual(quick_sort([1], lambda value: value), [1])
        self.assertEqual(quick_sort([1, 2, 3, 4], lambda value: value), [1, 2, 3, 4])


if __name__ == "__main__":
    unittest.main()