from datetime import datetime, timedelta
from bastion import tenant_isolation

# Create multiple tenants with different resource allocations
start_time = datetime.now()
tenants = {
    'tenant1': 3,  # 3 units of resource
    'tenant2': 2,  # 2 units of resource
    'tenant3': 1  # 1 unit of resource
}

# Isolate resources from 'tenant1' to 'tenant3'
for i in range(5):
    tenant_isolation.isolate_resource('tenant1', 1)
    print(f'Tenant 1 has {tenant_isolation.get_tenant_resources("tenant1")} resources left at {start_time + timedelta(seconds=i)}')
