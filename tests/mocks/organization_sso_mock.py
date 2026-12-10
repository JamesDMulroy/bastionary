#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
import random
import numpy as np

from organization_sso import OrganizationSSO

class MockOrganizationSSOFactory:
    def create_mock_organizations(self, num_organizations):
        organizations = []
        for _ in range(num_organizations):
            organization_id = "org" + str(_)
            organization_name = "org_" + str(_)
            organization_description = "description_" + str(_)
            organization_address = "address_" + str(_)
            organization_contact = "contact_" + str(_)
            organization_employees = 10 + _ * 5
            organization_revenue = 100 + _ * 1000

            organization = OrganizationSSO(
                organization_id,
                organization_name,
                organization_description,
                organization_address,
                organization_contact,
                organization_employees,
                organization_revenue
            )
            organizations.append(organization)
        return organizations

    def create_mock_sso_session(self, num_sso_sessions):
        sso_sessions = []
        for _ in range(num_sso_sessions):
            session_id = "ss" + str(_)
            session_start_time = random.randint(0, 1000)
            session_end_time = random.randint(0, 2000)
            session_duration = session_end_time - session_start_time

            sso_session = OrganizationSSO.Session(
                session_id,
                session_start_time,
                session_end_time,
                session_duration
            )
            sso_sessions.append(sso_session)
        return sso_sessions

    def create_mock_sso_users(self, num_sso_users):
        sso_users = []
        for _ in range(num_sso_users):
            user_id = "user" + str(_)
            user_name = "user_" + str(_)
            user_email = "email_" + str(_)

            sso_user = OrganizationSSO.SSOUser(
                user_id,
                user_name,
                user_email
            )
            sso_users.append(sso_user)
        return sso_users
