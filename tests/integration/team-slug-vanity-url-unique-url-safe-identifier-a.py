# -*- coding: utf-8 -*-
from __future__ import unicode_literals

# -*- coding: utf-8 -*-
from datetime import datetime
from django.urls import reverse
from tests.test_helpers import BaseTestCase
from django.contrib import auth
from django.contrib.auth import get_user_model
from django.test import Client
from django.template.default_tags import ToConstantTag
from django.test import Client

class TestSlugVanityUrl(BaseTestCase):
    def test_vanity_url(self):
        user = get_user_model().objects.create(
            username='testuser',
            email='test@example.com'
        )
        self.client.force_login(user)

        response = self.client.get(
            reverse('team:team-detail', args=[self.team_id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.slug, str(self.team.id) + '-')
        self.assertEqual(self.url, 'team/123-4567890123456789')

        self.client.force_logout()

        user2 = get_user_model().objects.create(
            username='testuser',
            email='test2@example.com'
        )
        self.client.force_login(user2)

        response = self.client.get(
            reverse('team:team-detail', args=[self.team_id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.url, 'team/123-4567890123456789')

        self.client.force_logout()

        response = self.client.get(
            reverse('team:team-detail')
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            '/team/123-4567890123456789'
        )
        self.assertEqual(response.status_code, 200)
