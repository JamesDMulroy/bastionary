# 0002-database.md

## Database Choice

### Overview

Bastionary is a web application that utilizes a database to store and retrieve data. This document outlines the choice of database for the project and its justification.

### Why

We chose to use a database because it provides the following benefits:

*   **Data persistence**: A database allows us to store data in a structured and organized manner, providing a single source of truth for our application's data.
*   **Data querying**: A database provides a powerful querying mechanism, enabling us to retrieve data efficiently and effectively.
*   **Data scalability**: A database allows us to store and retrieve large amounts of data while maintaining performance.

### Alternatives

We considered the following alternatives for our database choice:

*   **Postgres**: A popular and powerful relational database system that offers ACID compliance, robust transactions, and a wide range of data types.
*   **SQLite**: A self-contained, serverless, single-file database that provides a simple and lightweight solution for small to medium-sized applications.
*   **MongoDB**: A document-based NoSQL database that offers high performance, flexible schema design, and horizontal scaling.

### Choice

We chose to use **Postgres** as our database for the following reasons:

*   **ACID compliance**: Postgres provides a robust and reliable way to manage transactions, ensuring data consistency and integrity.
*   **Robust transactions**: Postgres offers robust transactional capabilities, enabling us to perform complex operations with confidence.
*   **Wide range of data types**: Postgres supports a wide range of data types, including JSON, XML, and array types.

### Future Considerations

*   **Performance**: As the application grows, we will need to consider performance optimization techniques to ensure that our database remains performant.
*   **Scalability**: We will need to consider horizontal scaling strategies to ensure that our database can handle increased traffic and data volume.
*   **Backup and recovery**: We will need to develop a robust backup and recovery strategy to ensure that our data is safe in case of a disaster or outage.
