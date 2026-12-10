import bastionary

class MyProject:
    def __init__(self, author, version):
        self.author = author
        self.version = version

    def get_license_info(self):
        license = License(author=self.author, version=self.version)
        return license.get_license_string()

project = MyProject(author='John Doe', version='1.0')
license_string = project.get_license_info()
print(license_string)
