import license_machines

class CustomLicense(license_machines.LicenseMachine):
    def __init__(self):
        super().__init__(custom_conditions=True)

    def issue_license(self, data):
        conditions = """
            This license grants you permission to:
            - Use the software for personal, non-commercial use.
            - Distribute the software for free.
        """
        return self._issue_license(conditions, data)

license = CustomLicense()
license_data = {
    "name": "My Custom License",
    "version": "1.0",
    "owner": "My Company"
}
print(license.issue_license(license_data))
