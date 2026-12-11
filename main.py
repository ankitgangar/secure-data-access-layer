"""CLI and policy enforcement point for the ABAC demonstration."""
import json
import logging
from datetime import datetime
from pathlib import Path

from database import DB_PATH, RESOURCES, TENANTS, get_resource, initialize_database, read_records
from policy_engine import evaluate, load_policies

BASE = Path(__file__).resolve().parent


def load_users():
    return json.loads((BASE / 'users.json').read_text(encoding='utf-8'))


def create_logger():
    logger = logging.getLogger('abac.audit')
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.FileHandler(BASE / 'audit.log', encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(handler)
    return logger


def access_data(user, table, tenant, action, environment, config, logger, path=DB_PATH):
    """Enforce the policy before reading any records and audit every decision."""
    resource = get_resource(table, tenant)
    allowed, reason = (evaluate(user, resource, action, environment, config)
                       if resource else (False, 'Unknown resource.'))
    logger.info(json.dumps({
        'timestamp': datetime.now().astimezone().isoformat(),
        'user_id': user.get('user_id'), 'user_tenant': user.get('tenant'),
        'resource': table, 'resource_tenant': tenant, 'action': action,
        'environment': environment, 'decision': 'ALLOW' if allowed else 'DENY',
        'reason': reason
    }))
    records = read_records(table, tenant, path) if allowed else []
    return allowed, reason, records


def choose(label, options):
    print('\n' + label)
    for i, option in enumerate(options, 1):
        print(f'{i}. {option}')
    print('0. Exit')
    while True:
        value = input('Choice: ').strip()
        if value == '0':
            return None
        if value in [str(i) for i in range(1, len(options) + 1)]:
            return int(value) - 1
        print('Invalid choice. Try again.')


def main():
    initialize_database()
    config, users, logger = load_policies(), load_users(), create_logger()
    tables = list(RESOURCES)
    print('Secure Data Access Layer | ABAC demonstration')
    print('Persona selection is simulated, not real authentication.')
    print('Restricted data: 09:00–18:00 local time (end excluded).')
    while True:
        index = choose('Select persona:', [u['name'] for u in users])
        if index is None:
            break
        user = users[index]
        table_index = choose('Select table:', tables)
        if table_index is None:
            break
        tenant_index = choose('Select resource tenant:', TENANTS)
        if tenant_index is None:
            break
        action_index = choose('Select action:', ['read', 'write'])
        if action_index is None:
            break
        # Explicitly simulated time makes the classroom demo reproducible at any hour.
        while True:
            value = input('Simulated local hour (0-23, Enter for current hour): ').strip()
            if not value or (value.isascii() and value.isdecimal() and len(value) <= 2 and 0 <= int(value) <= 23):
                hour = int(value) if value else datetime.now().hour
                break
            print('Enter an hour from 0 to 23.')
        allowed, reason, records = access_data(user, tables[table_index], TENANTS[tenant_index],
            ['read', 'write'][action_index], {'hour': hour, 'simulated': bool(value)}, config, logger)
        print('\nDecision:', 'ALLOW' if allowed else 'DENY')
        print('Reason:', reason)
        if allowed:
            for record in records:
                print(record)
    print('Goodbye.')


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\nGoodbye.')
