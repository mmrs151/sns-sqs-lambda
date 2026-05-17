"""
Unit tests for DynamoDB query functions — Part 3

Patching strategy:
- Patch 'serverless.functions.create_appointment.queries.table' directly
- This is because boto3.resource is called at module level in queries.py
- Patching boto3.resource is too late — module already imported
"""
import unittest
from unittest.mock import patch, MagicMock


class TestGetClientAppointments(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.queries as q
        self.q = q

    def test_uses_client_date_index(self):
        mock_table = MagicMock()
        mock_table.query.return_value = {'Items': []}

        with patch.object(self.q, 'table', mock_table):
            self.q.get_client_appointments('client-123')
            kwargs = mock_table.query.call_args[1]
            self.assertEqual(kwargs['IndexName'], 'client-date-index')

    def test_returns_items_list(self):
        mock_table = MagicMock()
        mock_table.query.return_value = {
            'Items': [{'appointment_id': 'abc'}]
        }

        with patch.object(self.q, 'table', mock_table):
            result = self.q.get_client_appointments('client-123')
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]['appointment_id'], 'abc')

    def test_returns_empty_list_when_no_results(self):
        mock_table = MagicMock()
        mock_table.query.return_value = {'Items': []}

        with patch.object(self.q, 'table', mock_table):
            result = self.q.get_client_appointments('client-999')
            self.assertEqual(result, [])


class TestGetAppointmentsByDateRange(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.queries as q
        self.q = q

    def test_uses_client_date_index(self):
        mock_table = MagicMock()
        mock_table.query.return_value = {'Items': []}

        with patch.object(self.q, 'table', mock_table):
            self.q.get_appointments_by_date_range(
                'client-123',
                '2024-03-01T00:00:00',
                '2024-03-31T23:59:59'
            )
            kwargs = mock_table.query.call_args[1]
            self.assertEqual(kwargs['IndexName'], 'client-date-index')

    def test_does_not_use_scan(self):
        mock_table = MagicMock()
        mock_table.query.return_value = {'Items': []}

        with patch.object(self.q, 'table', mock_table):
            self.q.get_appointments_by_date_range(
                'client-123',
                '2024-03-01T00:00:00',
                '2024-03-31T23:59:59'
            )
            mock_table.scan.assert_not_called()


class TestGetAppointmentById(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.queries as q
        self.q = q

    def test_uses_get_item_not_query(self):
        mock_table = MagicMock()
        mock_table.get_item.return_value = {
            'Item': {'appointment_id': 'abc-123'}
        }

        with patch.object(self.q, 'table', mock_table):
            result = self.q.get_appointment_by_id('abc-123')
            mock_table.get_item.assert_called_once()
            mock_table.query.assert_not_called()
            self.assertEqual(result['appointment_id'], 'abc-123')

    def test_returns_none_when_not_found(self):
        mock_table = MagicMock()
        # No 'Item' key — appointment not found
        mock_table.get_item.return_value = {}

        with patch.object(self.q, 'table', mock_table):
            # Must use the real .get() not MagicMock's
            # Override get_item to return a real dict
            mock_table.get_item.return_value = {}
            result = self.q.get_appointment_by_id('nonexistent')
            self.assertIsNone(result)


class TestUpdateAppointmentStatus(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.queries as q
        self.q = q

    def test_calls_update_item_not_put_item(self):
        mock_table = MagicMock()

        with patch.object(self.q, 'table', mock_table):
            self.q.update_appointment_status('abc-123', 'completed')
            mock_table.update_item.assert_called_once()
            mock_table.put_item.assert_not_called()


if __name__ == '__main__':
    unittest.main()