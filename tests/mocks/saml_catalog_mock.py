"""
# saml_catalog factory

import numpy as np
import scipy

class SamlCatalog:
    def __init__(self, name):
        self.name = name

    def generate_data(self):
        return {
            'id': self.name,
            'data': self._generate_data()
        }

    def _generate_data(self):
        return np.random.rand(1000)

class SamlCatalogFactory:
    def create_catalog(self, name):
        return SamlCatalog(name)

    def create_data(self, name):
        return SamlCatalog(name).generate_data()

factory = SamlCatalogFactory()

def create_saml_catalog(name):
    return factory.create_catalog(name)

def create_saml_data(name):
    return factory.create_data(name)
"""

from typing import List
from dataclasses import dataclass
from typing import Optional

class SamlCatalog:
    data: List[Optional[np.ndarray]] = None

def create_saml_catalog(name: str) -> 'SamlCatalog':
    return SamlCatalog(name=name)

def get_default_catalog(name: str) -> SamlCatalog:
    return create_saml_catalog(name)
