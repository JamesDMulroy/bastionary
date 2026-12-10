# Perf Review Checklist

### Budget Impact

- **Estimated Budget Impact**: What are the estimated costs associated with the change (e.g., additional infrastructure costs, changes in personnel, etc.)?
  - Are the estimated costs in line with the project's budget constraints?
  - Are any cost-saving opportunities considered during the design process?

### Hot Paths

- **Identify Hot Paths**: Are there specific scenarios where users are experiencing performance issues?
  - How often do these hot paths occur?
  - Do these hot paths have a high likelihood of being accessed frequently?

### Queries

- **Query Optimization**: Are there opportunities to optimize database queries to reduce overhead?
  - Are there database queries that can be optimized using indexing or caching?

### Cache Strategy

- **Cache Strategy**: Should caching be applied to reduce the load on the database or network calls?
  - What type of caching fits best (e.g., application-level, database-level, storage)?
  - How will caching be implemented and maintained to avoid cache invalidation issues?

### Render Performance

- **Render Performance**: Are there opportunities to improve rendering performance (e.g., image compression, sprite sheets, etc.)?
  - Are there any third-party libraries that could be optimized for better rendering performance?
  - Have we considered using web workers or other techniques to offload rendering tasks?
