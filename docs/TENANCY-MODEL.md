# TENANCY-MODEL.md

## Single-Tenant vs Multi-Tenant choice for Bastionary

### Single-Tenant choice

In a single-tenant choice model, each tenant is the only user of the application. This means that each tenant has its own unique database and schema. This approach provides maximum isolation between tenants, as each tenant's data is stored separately and cannot be accessed by other tenants.

### Multi-Tenant choice

In a multi-tenant choice model, multiple tenants share the same database and schema. This approach is also known as multi-tenancy or shared-tenancy model. In this model, each tenant has its own isolated data, but it is stored in the same database.

### Isolation

In a single-tenant choice model, data isolation is achieved through the use of separate databases and schemas for each tenant. In a multi-tenant choice model, isolation is achieved through the use of row-level locking and other mechanisms to prevent tenants from accessing each other's data.

### Data Sharing

In a single-tenant choice model, data sharing is not possible between tenants. In a multi-tenant choice model, data can be shared between tenants through the use of views or other data access control mechanisms.


### Choosing between single-tenant and multi-tenant models

The choice between single-tenant and multi-tenant models depends on the specific needs of your application and use case. A single-tenant model is more suitable for applications that require strict data isolation and do not have a large number of tenants. A multi-tenant model is more suitable for applications that require high scalability and do not have strict data isolation requirements.

### Benefits of single-tenant model

*   Maximum data isolation between tenants
*   Easier to implement and maintain
*   Less complex to scale

### Benefits of multi-tenant model

*   Higher scalability
*   Lower costs
*   Easier to manage multiple tenants

### Conclusion

The choice between single-tenant and multi-tenant models depends on the specific needs of your application and use case.
