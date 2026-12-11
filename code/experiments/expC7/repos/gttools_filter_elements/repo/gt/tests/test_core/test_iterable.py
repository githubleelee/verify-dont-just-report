import os
import sys
import logging
import unittest

# Logging Setup
logging.basicConfig()
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Import Utility
tools_root_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if tools_root_dir not in sys.path:
    sys.path.append(tools_root_dir)
from gt.core import iterable as core_iter


class TestIterableCore(unittest.TestCase):
    def setUp(self):
        self.mocked_dict = {"apple": 3, "banana": 5, "cherry": 7, "date": 9}
        self.mocked_list = ["1", "2", "3", "a", "b", "c"]

    def test_get_list_difference(self):
        list_a = self.mocked_list
        list_b = ["1", "a"]
        expected = (["2", "3", "b", "c"], [])
        result = core_iter.get_list_difference(list_a=list_a, list_b=list_b)
        self.assertEqual(expected, result)

    def test_get_list_intersection(self):
        list_a = self.mocked_list
        list_b = ["1", "a"]
        expected = ["1", "a"]
        result = core_iter.get_list_intersection(list_a=list_a, list_b=list_b)
        self.assertEqual(expected, result)

    def test_get_list_missing_elements(self):
        list_a = self.mocked_list
        list_b = ["1", "a"]
        expected = ["2", "3", "b", "c"]
        result = core_iter.get_list_missing_elements(expected_list=list_a, result_list=list_b)
        self.assertEqual(expected, result)

    def test_make_flat_list(self):
        list_a = ["1"]
        list_b = ["2", ["3"]]
        list_c = [[["4"]], ["5"]]
        list_d = []
        list_e = [[[[[["6"]]]]]]
        expected = ["1", "2", "3", "4", "5", "6"]
        result = core_iter.make_flat_list(list_a, list_b, list_c, list_d, list_e)
        self.assertEqual(expected, result)

    def test_get_list_missing_elements_two(self):
        list_a = ["1", "2", "a", "b"]
        list_b = ["1", "a"]
        expected = ["2", "b"]
        result = core_iter.get_list_missing_elements(expected_list=list_a, result_list=list_b)
        self.assertEqual(expected, result)

    def test_next_item(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "banana")
        self.assertEqual(next_item, ("cherry", 7))

    def test_no_next_item(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "date")
        self.assertIsNone(next_item)

    def test_cycle_enabled(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "date", cycle=True)
        self.assertEqual(next_item, ("apple", 3))

    def test_cycle_disabled(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "date", cycle=False)
        self.assertIsNone(next_item)

    def test_next_item_last_key(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "cherry")
        self.assertEqual(next_item, ("date", 9))

    def test_cycle_enabled_last_key(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "cherry", cycle=True)
        self.assertEqual(next_item, ("date", 9))

    def test_cycle_disabled_last_key(self):
        next_item = core_iter.get_next_dict_item(self.mocked_dict, "date", cycle=False)
        self.assertIsNone(next_item)

    def test_remove_duplicates(self):
        self.assertEqual(core_iter.remove_list_duplicates([1, 2, 2, 3, 4, 4, 5]), [1, 2, 3, 4, 5])
        self.assertEqual(core_iter.remove_list_duplicates([1, 1, 1, 1, 1]), [1])
        self.assertEqual(core_iter.remove_list_duplicates([5, 4, 3, 2, 1]), [1, 2, 3, 4, 5])
        self.assertEqual(core_iter.remove_list_duplicates([]), [])

    def test_remove_duplicates_ordered(self):
        self.assertEqual(core_iter.remove_list_duplicates_ordered([1, 2, 2, 3, 4, 4, 5]), [1, 2, 3, 4, 5])
        self.assertEqual(core_iter.remove_list_duplicates_ordered([1, 1, 1, 1, 1]), [1])
        self.assertEqual(core_iter.remove_list_duplicates_ordered([5, 4, 3, 2, 1]), [5, 4, 3, 2, 1])
        self.assertEqual(core_iter.remove_list_duplicates_ordered([]), [])

    def test_compare_identical_dict_values_types_identical_keys(self):
        dict1 = {"a": 1, "b": 2, "c": 3}
        dict2 = {"c": 3, "a": 1, "b": 2}
        expected = True
        result = core_iter.compare_identical_dict_keys(dict1, dict2)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_different_keys(self):
        dict1 = {"a": 1, "b": 2}
        dict2 = {"c": 3, "d": 4}
        expected = False
        result = core_iter.compare_identical_dict_keys(dict1, dict2)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_empty_dicts(self):
        dict1 = {}
        dict2 = {}
        expected = True
        result = core_iter.compare_identical_dict_keys(dict1, dict2)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_one_empty_dict(self):
        dict1 = {"a": 1, "b": 2}
        dict2 = {}
        expected = False
        result1 = core_iter.compare_identical_dict_keys(dict1, dict2)
        result2 = core_iter.compare_identical_dict_keys(dict2, dict1)
        self.assertEqual(expected, result1)
        self.assertEqual(expected, result2)

    def test_compare_identical_dict_values_types_identical_dicts(self):
        dict1 = {"a": 1, "b": "hello", "c": [1, 2, 3]}
        dict2 = {"a": 2, "b": "world", "c": [4, 5, 6]}
        expected = True
        result = core_iter.compare_identical_dict_values_types(dict1, dict2)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_with_none(self):
        dict1 = {"a": 1, "b": "hello", "c": [1, 2, 3]}
        dict2 = {"a": 2, "b": "world", "c": None}
        expected = True
        result = core_iter.compare_identical_dict_values_types(dict1, dict2, allow_none=True)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_different_types(self):
        dict1 = {"a": 1, "b": "hello"}
        dict2 = {"a": "string", "b": 123}
        expected = False
        result = core_iter.compare_identical_dict_values_types(dict1, dict2)
        self.assertEqual(expected, result)

    def test_compare_identical_dict_values_types_missing_key(self):
        dict1 = {"a": 1, "b": "hello"}
        dict2 = {"a": 1, "c": "world"}
        expected = False
        result = core_iter.compare_identical_dict_values_types(dict1, dict2)
        self.assertEqual(expected, result)

    def test_round_numbers_in_list_integers(self):
        input_list = [1, 2, 3]
        expected_result = [1, 2, 3]
        result = core_iter.round_numbers_in_list(input_list, num_digits=0)
        self.assertEqual(result, expected_result)

    def test_round_numbers_in_list_floats(self):
        input_list = [1.2345, 2.6789, 3.0]
        expected_result = [1, 3, 3]
        result = core_iter.round_numbers_in_list(input_list, num_digits=0)
        self.assertEqual(result, expected_result)

    def test_round_numbers_in_list_to_2_digits(self):
        input_list = [1.2345, 2.6789, 3.0]
        expected_result = [1.23, 2.68, 3.0]
        result = core_iter.round_numbers_in_list(input_list, num_digits=2)
        self.assertEqual(result, expected_result)

    def test_round_numbers_in_list_ignore_non_numeric_values(self):
        input_list = [1, "two", 3.5, "four"]
        expected_result = [1, "two", 4, "four"]
        result = core_iter.round_numbers_in_list(input_list, num_digits=0)
        self.assertEqual(result, expected_result)

    def test_dict_as_formatted_str_default_formatting(self):
        input_dict = {"a": 1, "b": {"c": 2, "d": {"e": 3}}}
        expected = "{\n 'a': 1, 'b': {'c': 2, 'd': {'e': 3}}\n}"
        result = core_iter.dict_as_formatted_str(input_dict)
        self.assertEqual(expected, result)

    def test_dict_as_formatted_str_custom_formatting(self):
        input_dict = {"x": [1, 2, 3], "y": {"z": "hello"}}
        expected = "{\n  'x': [1, 2, 3],\n  'y': {'z': 'hello'}\n}"
        result = core_iter.dict_as_formatted_str(input_dict, indent=2, width=30, format_braces=True)
        self.assertEqual(expected, result)

    def test_dict_as_formatted_str_sort_dicts(self):
        input_dict = {"b": 2, "a": 1, "c": {"z": 26, "y": 25}}
        expected = "{\n 'a': 1,\n 'b': 2,\n 'c': {'y': 25, 'z': 26}\n}"
        result = core_iter.dict_as_formatted_str(input_dict, width=30)
        self.assertEqual(expected, result)

    def test_dict_as_formatted_str_custom_depth(self):
        input_dict = {"a": {"b": {"c": {"d": 42}}}}
        expected = "{\n 'a': {'b': {...}}\n}"
        result = core_iter.dict_as_formatted_str(input_dict, depth=2)
        self.assertEqual(expected, result)

    def test_dict_as_formatted_str_no_format_braces(self):
        input_dict = {"a": 1, "b": {"c": 2}}
        expected = "{'a': 1, 'b': {'c': 2}}"
        result = core_iter.dict_as_formatted_str(input_dict, format_braces=False)
        self.assertEqual(expected, result)

    def test_dict_as_formatted_str_no_format_braces_on_key_per_line(self):
        input_dict = {"a": 1, "b": {"c": 2}}
        expected = "{'a': 1,\n 'b': {'c': 2}}"
        result = core_iter.dict_as_formatted_str(input_dict, format_braces=False, one_key_per_line=True)
        self.assertEqual(expected, result)

    def test_sort_dict_by_keys_integer_keys(self):
        input_dict = {3: "three", 1: "one", 2: "two"}
        expected_result = {1: "one", 2: "two", 3: "three"}
        result = core_iter.sort_dict_by_keys(input_dict)
        self.assertEqual(expected_result, result)

    def test_sort_dict_by_keys_empty_dict(self):
        input_dict = {}
        expected_result = {}
        result = core_iter.sort_dict_by_keys(input_dict)
        self.assertEqual(expected_result, result)

    def test_sort_dict_by_keys_mixed_keys(self):
        # Test case with mixed keys (integer and string)
        input_dict = {"b": "banana", "a": "apple", 2: "two", 1: "one"}
        expected_result = {1: "one", 2: "two", "a": "apple", "b": "banana"}
        result = core_iter.sort_dict_by_keys(input_dict)
        self.assertEqual(expected_result, result)

    def test_filter_list_by_type_strings(self):
        input_list = ["world", 2, 3.5, None, "hello", 42]
        desired_data_type = str
        result = core_iter.filter_list_by_type(input_list, desired_data_type)
        expected = ["world", "hello"]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_integers(self):
        input_list = ["world", 2, 3.5, None, "hello", 42]
        desired_data_type = int
        result = core_iter.filter_list_by_type(input_list, desired_data_type)
        expected = [2, 42]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_floats(self):
        input_list = ["world", 2, 3.5, None, "hello", 42]
        desired_data_type = float
        result = core_iter.filter_list_by_type(input_list, desired_data_type)
        expected = [3.5]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_none(self):
        input_list = ["world", 2, 3.5, None, "hello", 42]
        desired_data_type = type(None)
        result = core_iter.filter_list_by_type(input_list, desired_data_type)
        expected = [None]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_none_with_num_items(self):
        input_list = ["world", 2, 3.5, None, "hello", 42]
        desired_data_type = type(None)
        result = core_iter.filter_list_by_type(input_list, desired_data_type, num_items=4)
        expected = []
        self.assertEqual(expected, result)

    def test_filter_list_by_type_lists_with_num_items(self):
        input_list = ["world", [1, 2, 3], "hello", [4, 5]]
        desired_data_type = list
        result = core_iter.filter_list_by_type(input_list, desired_data_type, num_items=3)
        expected = [[1, 2, 3]]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_tuples_with_num_items(self):
        input_list = ["world", (1, 2, 3), "hello", (4, 5)]
        desired_data_type = tuple
        result = core_iter.filter_list_by_type(input_list, desired_data_type, num_items=3)
        expected = [(1, 2, 3)]
        self.assertEqual(expected, result)

    def test_filter_list_by_type_dicts_with_num_items(self):
        input_list = ["world", {"a": 1, "b": 2}, "hello", {"x": 10, "y": 20, "z": 30}]
        desired_data_type = dict
        result = core_iter.filter_list_by_type(input_list, desired_data_type, num_items=2)
        expected = [{"a": 1, "b": 2}]
        self.assertEqual(expected, result)

    def test_multiply_collection_by_number_list_multiplication(self):
        original_list = [1, 2, 3, 4]
        multiplier = 0.5
        expected = [0.5, 1, 1.5, 2]
        result = core_iter.multiply_collection_by_number(original_list, multiplier)
        self.assertEqual(expected, result)

    def test_multiply_collection_by_number_tuple_multiplication(self):
        original_tuple = (1, 2, 3, 4)
        multiplier = 2
        expected = (2, 4, 6, 8)
        result = core_iter.multiply_collection_by_number(original_tuple, multiplier)
        self.assertEqual(expected, result)

    def test_multiply_collection_by_number_nested_list_multiplication(self):
        original_list = [1, [2, 3], 4]
        multiplier = 0.5
        expected = [0.5, [1, 1.5], 2]
        result = core_iter.multiply_collection_by_number(original_list, multiplier)
        self.assertEqual(expected, result)

    def test_multiply_collection_by_number_nested_tuple_multiplication(self):
        original_tuple = (1, (2, 3), 4)
        multiplier = 2
        expected = (2, (4, 6), 8)
        result = core_iter.multiply_collection_by_number(original_tuple, multiplier)
        self.assertEqual(expected, result)

    def test_multiply_collection_by_number_invalid_input_type(self):
        with self.assertRaises(TypeError):
            core_iter.multiply_collection_by_number(collection=123, number=0.5)

    def test_multiply_collection_by_number_non_numeric_elements(self):
        original_list = [1, "a", 3, "b"]
        multiplier = 2
        expected = [2, "a", 6, "b"]
        result = core_iter.multiply_collection_by_number(original_list, multiplier)
        self.assertEqual(expected, result)

    def test_get_unique_name_list_no_duplicates(self):
        # Test when all names are unique
        string_list = ["apple", "banana", "orange"]
        expected = ["apple", "banana", "orange"]
        result = core_iter.get_unique_name_list(string_list)
        self.assertEqual(expected, result)

    def test_get_unique_name_list_with_duplicates(self):
        # Test when there are duplicates in the list
        string_list = ["apple", "banana", "apple", "banana", "orange", "apple"]
        expected = ["apple", "banana", "apple_1", "banana_1", "orange", "apple_2"]
        result = core_iter.get_unique_name_list(string_list, non_unique_separator="_")
        self.assertEqual(expected, result)

    def test_get_unique_name_list_with_duplicates_no_separator(self):
        # Test when there are duplicates in the list
        string_list = ["apple", "banana", "apple", "banana", "orange", "apple"]
        expected = ["apple", "banana", "apple1", "banana1", "orange", "apple2"]
        result = core_iter.get_unique_name_list(string_list, non_unique_separator="")
        self.assertEqual(expected, result)

    def test_get_unique_name_list_empty_list(self):
        # Test with an empty list
        string_list = []
        expected = []
        result = core_iter.get_unique_name_list(string_list)
        self.assertEqual(expected, result)

    def test_get_unique_name_list_custom_separator(self):
        # Test with a custom separator for duplicates
        string_list = ["apple", "apple", "apple"]
        expected = ["apple", "apple-1", "apple-2"]
        result = core_iter.get_unique_name_list(string_list, non_unique_separator="-")
        self.assertEqual(expected, result)

    def test_get_unique_name_list_single_item(self):
        # Test when there's only one item in the list
        string_list = ["apple"]
        expected = ["apple"]
        result = core_iter.get_unique_name_list(string_list)
        self.assertEqual(expected, result)

    def test_get_unique_name_list_all_duplicates(self):
        # Test when all items are the same
        string_list = ["apple", "apple", "apple"]
        expected = ["apple", "apple_1", "apple_2"]
        result = core_iter.get_unique_name_list(string_list, non_unique_separator="_")
        self.assertEqual(expected, result)

    def test_get_unique_name_list_similar_names(self):
        # Test with similar names to ensure no collisions
        string_list = ["proxy", "proxy", "proxy1", "proxy2"]
        expected = ["proxy", "proxy_1", "proxy1", "proxy2"]
        result = core_iter.get_unique_name_list(string_list, non_unique_separator="_")
        self.assertEqual(expected, result)

    def test_add_unique_dict_key_new_entry(self):
        """Test adding a new key that does not exist in the dictionary."""
        input_dict = {"greet": "hello"}
        expected = {"greet": "hello", "welcome": "world"}
        result = core_iter.add_unique_dict_key(input_dict, "welcome", "world")
        self.assertEqual(expected, result)

    def test_add_unique_dict_key_existing_key(self):
        """Test adding a key that already exists in the dictionary."""
        input_dict = {"hello": "world"}
        expected = {"hello": "world", "hello1": "people"}
        result = core_iter.add_unique_dict_key(input_dict, "hello", "people")
        self.assertEqual(expected, result)

    def test_add_unique_dict_key_multiple_conflicts(self):
        """Test adding a key with multiple conflicts in the dictionary."""
        input_dict = {"hello": "world", "hello1": "people"}
        expected = {"hello": "world", "hello1": "people", "hello2": "again"}
        result = core_iter.add_unique_dict_key(input_dict, "hello", "again")
        self.assertEqual(expected, result)

    def test_add_unique_dict_key_no_conflict(self):
        """Test adding a key with no conflict in the dictionary."""
        input_dict = {}
        expected = {"new_key": "new_value"}
        result = core_iter.add_unique_dict_key(input_dict, "new_key", "new_value")
        self.assertEqual(expected, result)

    def test_filter_elements_include_and_exclude(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test that 'cube*' includes cubes and excludes those ending with '1'
        result = core_iter.filter_elements(elements, include_filter="cube*", exclude_filter="*1")
        expected = ["cube2"]
        self.assertEqual(result, expected)

    def test_filter_elements_include_only(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test that 'cube*' includes only cubes, no exclusion filter
        result = core_iter.filter_elements(elements, include_filter="cube*", exclude_filter="")
        expected = ["cube1", "cube2"]
        self.assertEqual(result, expected)

    def test_filter_elements_exclude_only(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test that '*1' excludes any element with '1' in the name, no inclusion filter
        result = core_iter.filter_elements(elements, include_filter="*", exclude_filter="*1")
        expected = ["cube2", "sphere2", "pyramid"]
        self.assertEqual(result, expected)

    def test_filter_elements_empty_list(self):
        elements = []

        # Test with an empty list (should return empty list)
        result = core_iter.filter_elements(elements, include_filter="*", exclude_filter="*")
        expected = []
        self.assertEqual(result, expected)

    def test_filter_elements_wildcard_include(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test with wildcard include "*" to match everything, but exclude 'sphere*'
        result = core_iter.filter_elements(elements, include_filter="*", exclude_filter="sphere*")
        expected = ["cube1", "cube2", "pyramid"]
        self.assertEqual(result, expected)

    def test_filter_elements_exact_match_include_exclude(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test exact match include ('cube1') and exclude ('sphere1')
        result = core_iter.filter_elements(elements, include_filter="cube1", exclude_filter="sphere1")
        expected = ["cube1"]
        self.assertEqual(result, expected)

    def test_filter_elements_separated_by_commas(self):
        elements = ["cube1", "sphere1", "cube2", "sphere2", "pyramid"]

        # Test exact match include ('cube1') and exclude ('sphere1')
        result = core_iter.filter_elements(elements, include_filter="cube*, sphere*", exclude_filter="sphere1")
        expected = ["cube1", "cube2", "sphere2"]
        self.assertEqual(result, expected)
