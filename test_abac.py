"""Tests for policy decisions, enforcement and audit logging."""
import copy
import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import get_resource, initialize_database
from main import access_data, load_users
from policy_engine import evaluate, load_policies


class TestABAC(unittest.TestCase):
    def setUp(self):
        self.alice, self.bob, self.charlie = load_users()
        self.config = load_policies()
        self.env = {'hour': 10}

    def decision(self, user, table, tenant, action='read', hour=10):
        return evaluate(user, get_resource(table, tenant), action, {'hour': hour}, self.config)[0]

    def test_authorized_access(self):
        self.assertTrue(self.decision(self.alice, 'finance_data', 'Company A'))
        self.assertTrue(self.decision(self.bob, 'sales_data', 'Company B'))
        self.assertTrue(self.decision(self.charlie, 'public_analytics', 'Company A'))

    def test_wrong_department(self):
        self.assertFalse(self.decision(self.alice, 'sales_data', 'Company A'))

    def test_cross_tenant(self):
        self.assertFalse(self.decision(self.alice, 'finance_data', 'Company B'))

    def test_insufficient_clearance(self):
        user = {**self.alice, 'clearance': 'low'}
        self.assertFalse(self.decision(user, 'finance_data', 'Company A'))

    def test_partner_restriction(self):
        user = {**self.charlie, 'clearance': 'high', 'department': 'Finance'}
        self.assertFalse(self.decision(user, 'finance_data', 'Company A'))

    def test_environment(self):
        for hour in (8, 18, 23, -1):
            self.assertFalse(self.decision(self.alice, 'finance_data', 'Company A', hour=hour))
        self.assertTrue(self.decision(self.alice, 'finance_data', 'Company A', hour=9))

    def test_unsupported_action(self):
        self.assertFalse(self.decision(self.alice, 'finance_data', 'Company A', 'write'))

    def test_default_deny(self):
        config = copy.deepcopy(self.config)
        config['policies'] = []
        self.assertFalse(evaluate(self.alice, get_resource('finance_data', 'Company A'), 'read', self.env, config)[0])

    def test_enforcement_and_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.db'
            initialize_database(path)
            logger = logging.getLogger('abac.test')
            with self.assertLogs(logger, level='INFO') as logs:
                allowed, _, rows = access_data(self.alice, 'finance_data', 'Company A', 'read', self.env, self.config, logger, path)
                self.assertTrue(allowed)
                self.assertTrue(rows)
                self.assertTrue(all(row['tenant'] == 'Company A' for row in rows))
                with patch('main.read_records') as reader:
                    denied, _, rows = access_data(self.alice, 'finance_data', 'Company B', 'read', self.env, self.config, logger, path)
                    self.assertFalse(denied)
                    self.assertEqual(rows, [])
                    reader.assert_not_called()
                    self.assertFalse(access_data(self.alice, 'invalid_table', 'Company A', 'read', self.env, self.config, logger, path)[0])
                    reader.assert_not_called()
            self.assertEqual([json.loads(r.getMessage())['decision'] for r in logs.records], ['ALLOW', 'DENY', 'DENY'])
            self.assertNotIn('150000', logs.output[0])


if __name__ == '__main__':
    unittest.main()
