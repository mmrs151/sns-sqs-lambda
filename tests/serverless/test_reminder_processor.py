"""
Unit tests for reminder_processor Lambda — Part 4

Tests:
- Which appointment statuses should receive reminders
- Which should be skipped
"""
import unittest


class TestShouldSendReminder(unittest.TestCase):
    """
    reminder_processor must filter appointments correctly.
    Wrong filter = spam clients or miss real reminders.
    """

    def setUp(self):
        import serverless.functions.reminder_processor.app as app
        self.app = app

    def test_scheduled_gets_reminder(self):
        appt = {'status': 'scheduled', 'appointment_id': 'abc'}
        self.assertTrue(self.app.should_send_reminder(appt))

    def test_confirmed_gets_reminder(self):
        appt = {'status': 'confirmed', 'appointment_id': 'abc'}
        self.assertTrue(self.app.should_send_reminder(appt))

    def test_cancelled_skipped(self):
        appt = {'status': 'cancelled', 'appointment_id': 'abc'}
        self.assertFalse(self.app.should_send_reminder(appt))

    def test_completed_skipped(self):
        appt = {'status': 'completed', 'appointment_id': 'abc'}
        self.assertFalse(self.app.should_send_reminder(appt))

    def test_weather_review_skipped(self):
        """
        Under human review — do not send reminder
        until the situation is resolved.
        """
        appt = {'status': 'weather_review', 'appointment_id': 'abc'}
        self.assertFalse(self.app.should_send_reminder(appt))

    def test_needs_reassignment_skipped(self):
        """
        No team member assigned yet.
        Sending a reminder would confuse the client.
        """
        appt = {'status': 'needs_reassignment', 'appointment_id': 'abc'}
        self.assertFalse(self.app.should_send_reminder(appt))

    def test_in_progress_skipped(self):
        """Already happening — reminder serves no purpose"""
        appt = {'status': 'in_progress', 'appointment_id': 'abc'}
        self.assertFalse(self.app.should_send_reminder(appt))


if __name__ == '__main__':
    unittest.main()