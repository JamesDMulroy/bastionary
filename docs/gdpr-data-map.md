# Define GDPR data map for Bastionary
data_map = {
    'User Data': {
        'Source': 'User Input, User Registration',
        'Storage': 'Bastionary Database',
        'Retention': 'Indefinitely',
        'Lawful Basis': 'Explicit Consent'
    },
    'Transaction Data': {
        'Source': 'User Transactional Activities',
        'Storage': 'Bastionary Database',
        'Retention': '1 year',
        'Lawful Basis': 'Performance of Contract'
    },
    'Communication Data': {
        'Source': 'User Communication Activities',
        'Storage': 'Bastionary Database',
        'Retention': '6 years',
        'Lawful Basis': 'Legitimate Interest'
    },
    'Marketing Data': {
        'Source': 'User Marketing Activities',
        'Storage': 'Bastionary Database',
        'Retention': '3 years',
        'Lawful Basis': 'Legitimate Interest'
    },
    'System Logs': {
        'Source': 'System Logs and Error Reports',
        'Storage': 'Bastionary Database',
        'Retention': '1 year',
        'Lawful Basis': 'Legitimate Interest'
    }
}
