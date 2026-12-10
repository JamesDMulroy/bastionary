# pylint: disable=too-many-arguments,too-many-lines

import pytest
import requests
import saml2
from saml2.config import Configuration
from saml2.saml import SAML1a2, SAML2AATKTenant, SAML2ECSASubject
from saml2.samlp import SAML2ECSASubject
from saml2.samlp import SAML2ECSASubjectSession
from saml2.samlp import SAML1a2
from saml2.saml2 import SAML2ECSASubjectTTL
from saml2.saml2 import SAML2ECSASubjectTTL
from saml2.saml2 import SAML2ECSASubjectTTL
from saml2.saml2 import SAML2ECSASubjectTTL
from saml2.saml2 import SAML2ECSASubjectTTL
from saml2.saml2 import SAML2ECSASubject
from saml2.saml2 import SAML2ECSASubjectTTL

class TestSAMLProvisioning:
    def test_saml_provisioning_happy_path(self):
        configuration = Configuration.from_file('tests/provisioning/saml_config.json')
        saml2 = saml2.create_saml2()
        subject = SAML2ECSASubjectTTL.create(configuration, 'myuser', 'myemail', 'myrole')
        response = requests.post('http://example.com/saml/endpoint', headers={'Content-Type': 'application/x-www-form-urlencoded', 'X-Forwarded-For': '127.0.0.1'}, data=saml2.to_saml())
        session = SAML2ECSASubjectSession.create(configuration, subject)
        assert session is not None

    def test_saml_provisioning_failure_path(self):
        configuration = Configuration.from_file('tests/provisioning/saml_config.json')
        saml2 = saml2.create_saml2()
        subject = SAML2ECSASubjectTTL.create(configuration, 'myuser', 'myemail', 'myrole')
        response = requests.post('http://example.com/saml/endpoint', headers={'Content-Type': 'application/x-www-form-urlencoded', 'X-Forwarded-For': '127.0.0.1'}, data=saml2.to_saml())
        assert response.status_code == 500
        with pytest.raises(requests.RequestException): 
            SAML2ECSASubjectSession.create(configuration, subject)
