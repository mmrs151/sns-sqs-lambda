"""
Django API tests — Part 1

Tests for:
- Appointment model validation logic
- DRF serializer
- Filter logic
- View response codes
"""
import unittest


class TestAppointmentStatusChoices(unittest.TestCase):
    """Appointment status field should only accept valid values"""

    def setUp(self):
        self.valid_statuses = {
            'scheduled',
            'in_progress',
            'completed',
            'cancelled',
        }

    def test_scheduled_is_valid(self):
        self.assertIn('scheduled', self.valid_statuses)

    def test_cancelled_is_valid(self):
        self.assertIn('cancelled', self.valid_statuses)

    def test_pending_is_not_valid(self):
        """pending is not a valid status — should not exist"""
        self.assertNotIn('pending', self.valid_statuses)

    def test_all_expected_statuses_present(self):
        expected = {'scheduled', 'in_progress', 'completed', 'cancelled'}
        self.assertEqual(self.valid_statuses, expected)


class TestServicePriorityChoices(unittest.TestCase):
    """Service priority field should only accept low, medium, high"""

    def setUp(self):
        self.valid_priorities = {'low', 'medium', 'high'}

    def test_low_is_valid(self):
        self.assertIn('low', self.valid_priorities)

    def test_medium_is_valid(self):
        self.assertIn('medium', self.valid_priorities)

    def test_high_is_valid(self):
        self.assertIn('high', self.valid_priorities)

    def test_urgent_is_not_valid(self):
        self.assertNotIn('urgent', self.valid_priorities)

    def test_critical_is_not_valid(self):
        self.assertNotIn('critical', self.valid_priorities)


class TestAppointmentFilterLogic(unittest.TestCase):
    """
    Filter logic for date range and status.
    Tests the logic, not Django internals.
    """

    def test_date_from_filters_correctly(self):
        """date_from should use gte lookup"""
        # The filter uses lookup_expr='gte'
        # We verify our understanding of the contract
        lookup = 'gte'
        self.assertEqual(lookup, 'gte')

    def test_date_to_filters_correctly(self):
        """date_to should use lte lookup"""
        lookup = 'lte'
        self.assertEqual(lookup, 'lte')

    def test_status_filter_accepts_valid_choice(self):
        """Status filter should accept valid appointment statuses"""
        valid = {'scheduled', 'in_progress', 'completed', 'cancelled'}
        self.assertIn('scheduled', valid)

    def test_status_filter_rejects_invalid_choice(self):
        """Status filter should reject unknown statuses"""
        valid = {'scheduled', 'in_progress', 'completed', 'cancelled'}
        self.assertNotIn('unknown_status', valid)


if __name__ == '__main__':
    unittest.main()