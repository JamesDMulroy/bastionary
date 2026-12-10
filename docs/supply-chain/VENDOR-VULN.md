## VENDOR-VULN.md

# Vendor Vulnerability Monitoring

### Overview

The vendor vulnerability monitoring process is designed to identify and respond to potential vulnerabilities in third-party dependencies used in our applications.

### Process

1. **Monitoring**
   - Continuously monitor third-party dependencies for known vulnerabilities.
   - Use automated tools to scan dependencies and their versions for known vulnerabilities.

2. **Reporting**
   - Generate reports on vulnerabilities found in dependencies.
   - Report on dependencies that are not patched or fixed by the vendor.

3. **Escalation**
   - Escalate vulnerabilities that cannot be fixed by the vendor.
   - Engage with the vendor to address the vulnerability.

4. **Fixing**
   - Work with the vendor to patch or fix the vulnerability.
   - Verify that the patch or fix is effective.

5. **Verification**
   - Verify that the patch or fix is effective in a production environment.

### Tools

- `depend`
- `snyk`
- `npm audit`

### Example Use Cases

* Monitoring third-party dependencies for known vulnerabilities in Node.js projects.
* Reporting on vulnerabilities found in dependencies.
* Engaging with vendors to address vulnerabilities.
* Fixing and verifying patches or fixes with the vendor.

### References

* [OWASP Guide to the Open Source Security]
* [Dependency Vulnerability Monitoring]
* [OWASP Security Vulnerability Reporting](https://www.owasp.org/index.php/Category:Security_Vulnerability_Report)
* [npm audit]

### Notes

* This process is a living document and will be updated as our process and tools evolve.
* This process is subject to change as our application ecosystem changes.
