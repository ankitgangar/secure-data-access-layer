"""Attribute-based policy decision point (PDP)."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load_policies():
    return json.loads((BASE / 'policies.json').read_text(encoding='utf-8'))


def evaluate(user, resource, action, environment, config):
    """Return (allowed, reason). Unmatched requests are denied."""
    if action != 'read':
        return False, 'Unsupported action: only read is implemented.'
    if not user.get('tenant') or user['tenant'] != resource.get('tenant'):
        return False, 'Cross-tenant access denied.'
    levels = config['clearance_levels']
    clearance = levels.get(user.get('clearance'))
    sensitivity = levels.get(resource.get('sensitivity'))
    if clearance is None or sensitivity is None or clearance < sensitivity:
        return False, 'Insufficient or unknown clearance.'
    hour = environment.get('hour')
    if type(hour) is not int or not 0 <= hour < 24:
        return False, 'Invalid environment time.'
    for policy in config['policies']:
        if user.get('employment_type') not in policy['employment_types']:
            continue
        if action not in policy['actions'] or resource['sensitivity'] not in policy['sensitivities']:
            continue
        if policy['same_department'] and (not user.get('department') or user['department'] != resource.get('department')):
            continue
        if not policy['start_hour'] <= hour < policy['end_hour']:
            continue
        return True, 'Matched policy: ' + policy['name']
    return False, 'No matching policy (employment, department, action or access hours).'
