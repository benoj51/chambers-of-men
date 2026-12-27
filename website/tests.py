from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from crm.models import ContactSubmission, Event, Member

from . import stories
from .views import PUBLIC_PAGES

SYNC_Q = {'sync': True, 'timeout': 30, 'orm': 'default'}
VALID = {'name': 'Test Man', 'email': 'test@example.com', 'consent': 'on'}


@override_settings(Q_CLUSTER=SYNC_Q)
class JoinTests(TestCase):

    def post(self, **changes):
        return self.client.post(reverse('signup'), {**VALID, **changes})

    def test_every_field_has_a_visible_label(self):
        html = self.client.get(reverse('join')).content.decode()
        for name in ('name', 'email', 'phone', 'city', 'how_heard', 'message', 'consent'):
            with self.subTest(field=name):
                self.assertIn(f'for="id_{name}"', html)

    def test_join_saves_the_details_and_thanks_him(self):
        response = self.post(phone='+44 7700 900123', city='Leeds', how_heard='church',
                             route='iron_circle', message='Hello')
        self.assertRedirects(response, reverse('join_thanks'))
        saved = ContactSubmission.objects.get()
        self.assertEqual((saved.phone, saved.city, saved.how_heard), ('+44 7700 900123', 'Leeds', 'church'))
        self.assertEqual(saved.message, 'Looking for: An Iron Circle\n\nHello')

    def test_consent_is_required(self):
        response = self.post(consent='')
        self.assertContains(response, 'Please tick the box', status_code=400)
        self.assertFalse(ContactSubmission.objects.exists())

    def test_bad_values_are_inline_errors_and_keep_what_he_typed(self):
        for changes in ({'email': 'nope'}, {'phone': '1' * 40}, {'city': 'x' * 200}):
            with self.subTest(changes=changes):
                response = self.post(**changes)
                self.assertContains(response, 'aria-invalid="true"', status_code=400)
                self.assertContains(response, 'value="Test Man"', status_code=400)
        self.assertFalse(ContactSubmission.objects.exists())

    def test_route_link_preselects_the_choice(self):
        response = self.client.get(reverse('join') + '?route=one_to_one')
        self.assertEqual(response.context['form'].initial, {'route': 'one_to_one'})
        self.assertEqual(self.client.get(reverse('join') + '?route=bogus').status_code, 200)


@override_settings(Q_CLUSTER=SYNC_Q, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class ContactTests(TestCase):

    def test_a_question_is_stored_without_starting_the_welcome_emails(self):
        with patch('crm.signals._run_agent_task') as task:
            self.client.post(reverse('contact'), {'name': 'A', 'email': 'a@example.com', 'message': 'Hi'})
        self.assertEqual(ContactSubmission.objects.get().how_heard, 'Contact page')
        task.assert_not_called()
        self.assertFalse(Member.objects.exists())
        self.assertEqual(mail.outbox, [])


class PageTests(TestCase):

    def test_public_pages_load_with_share_tags_and_no_placeholders(self):
        for name in PUBLIC_PAGES + ['join_thanks', 'blog_list']:
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()
                self.assertIn('og:image', html)
                self.assertEqual(html.count('<h1'), 1)
                self.assertNotIn('Coming Soon', html)
                self.assertNotIn('Marcus', html)
                self.assertNotIn('fonts.googleapis.com', html)
                self.assertNotIn('\u2014', html)

    def test_only_published_future_events_show(self):
        today = timezone.localdate()
        for name, days, published in (('Next', 7, True), ('Past', -7, True), ('Draft', 7, False)):
            Event.objects.create(name=f'{name} night', event_type='other',
                                 date=today + timedelta(days=days), is_published=published)
        for page in ('home', 'events'):
            response = self.client.get(reverse(page))
            self.assertContains(response, 'Next night')
            self.assertNotContains(response, 'Past night')
            self.assertNotContains(response, 'Draft night')

    def test_stories_appear_only_once_published(self):
        self.assertNotContains(self.client.get(reverse('home')), 'Men who have overcome')
        film = {'name': 'Test', 'line': 'A line', 'youtube_id': 'abcdefghijk'}
        with patch.object(stories, 'STORIES', [film]):
            for page in ('home', 'media'):
                self.assertContains(self.client.get(reverse(page)), 'embed/abcdefghijk')

    def test_robots_sitemap_and_404(self):
        self.assertContains(self.client.get('/robots.txt'), 'Sitemap: https://')
        self.assertContains(self.client.get('/sitemap.xml'), '/how-it-works/')
        self.assertContains(self.client.get('/nope/'), 'Back to home', status_code=404)
