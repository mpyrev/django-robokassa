# coding: utf-8
from unittest import TestCase
from urllib.parse import urlparse, parse_qs

from django.test import TestCase as DjangoTestCase, RequestFactory

from robokassa.forms import (
    RobokassaForm,
    RobokassaRecurringForm,
    ResultURLForm,
    SuccessRedirectForm,
    FailRedirectForm,
)
from robokassa.conf import LOGIN, PASSWORD1, PASSWORD2, FORM_TARGET
from robokassa.models import SuccessNotification
from robokassa.signals import result_received
from robokassa import views


class RobokassaFormTest(TestCase):

    def setUp(self):
        self.form = RobokassaForm(initial={
            'OutSum': 100.00,
            'InvId': 58,
            'Description': 'Холодильник "Бирюса"',
            'Email': 'vasia@example.com',
        })

    def testSignature(self):
        self.assertEqual(self.form._get_signature_string(),
                         '%s:100.0:58:%s:shpparam1=None:shpparam2=None' % (LOGIN, PASSWORD1))
        self.assertEqual(len(self.form.fields['SignatureValue'].initial), 32)

    def testSignatureMissingParams(self):
        form = RobokassaForm(initial = {'InvId': 5})
        self.assertEqual(form._get_signature_string(),
                         '%s::5:%s:shpparam1=None:shpparam2=None' % (LOGIN, PASSWORD1))

    def testRedirectUrl(self):
        url = self.form.get_redirect_url()
        self.assertTrue(url.startswith(FORM_TARGET), f'URL should start with FORM_TARGET: {url}')
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        self.assertEqual(qs.get('MerchantLogin'), ['test_login'])
        self.assertEqual(qs.get('OutSum'), ['100.0'])
        self.assertEqual(qs.get('InvId'), ['58'])
        self.assertEqual(qs.get('SignatureValue'), [self.form.fields['SignatureValue'].initial])
        self.assertIn('shpparam1', qs)
        self.assertIn('shpparam2', qs)


class RobokassaFormExtraTest(TestCase):
    def testExtra(self):
        form = RobokassaForm(initial={
            'InvId': 58,
            'OutSum': 100,
            'param1': 'value1',
            'param2': 'value2'
        })
        self.assertEqual(form._get_signature_string(),
                         '%s:100:58:%s:shpparam1=value1:shpparam2=value2' % (LOGIN, PASSWORD1))


class ResultURLTest(DjangoTestCase):

    def testFormExtra(self):
        form = ResultURLForm({
            'OutSum': '100',
            'InvId': '58',
            'SignatureValue': 'B2111A06F6B7A1E090D38367BF7032D9',
            'shpparam1': 'Vasia',
            'shpparam2': 'None',
        })
        self.assertTrue(form.is_valid())
        self.assertEqual(form._get_signature_string(),
                         '100:58:%s:shpparam1=Vasia:shpparam2=None' % (PASSWORD2))
        self.assertEqual(form.extra_params(), {'param1': 'Vasia', 'param2': 'None'})


    def testFormValid(self):

        self.assertTrue(ResultURLForm({
            'OutSum': '100',
            'InvId': '58',
            'SignatureValue': '877D3BAF8381F70E56638C3BC82580C5',
            'shpparam1': 'None',
            'shpparam2': 'None',
        }).is_valid())

        self.assertFalse(ResultURLForm({
            'OutSum': '101',
            'InvId': '58',
            'SignatureValue': '877D3BAF8381F70E56638C3BC82580C5',
            'shpparam1': 'None',
            'shpparam2': 'None',
        }).is_valid())

        self.assertFalse(ResultURLForm({
            'OutSum': '100',
            'InvId': '58',
            'SignatureValue': '877D3BAF8381F70E56638C3BC82580C5',
            'shpparam1': 'Vasia',
            'shpparam2': 'None',
        }).is_valid())

    def testEmptyFormValid(self):
        self.assertFalse(ResultURLForm().is_valid())


class RobokassaFormPostDataTest(TestCase):
    def test_get_post_data(self):
        form = RobokassaForm(initial={
            'OutSum': 100.00,
            'InvId': 58,
            'param1': 'a',
            'param2': 'b',
        })
        data = form.get_post_data()
        self.assertIn('MerchantLogin', data)
        self.assertIn('OutSum', data)
        self.assertIn('InvId', data)
        self.assertIn('SignatureValue', data)
        self.assertIn(data['OutSum'], ('100.00', '100.0'))
        self.assertEqual(data['InvId'], '58')
        self.assertEqual(len(data['SignatureValue']), 32)


class RobokassaRecurringFormTest(TestCase):
    def test_signature_string(self):
        form = RobokassaRecurringForm(initial={
            'InvoiceID': 100,
            'OutSum': 50,
            'param1': 'x',
            'param2': 'y',
        })
        expected = '%s:50:100:%s:shpparam1=x:shpparam2=y' % (LOGIN, PASSWORD1)
        self.assertEqual(form._get_signature_string(), expected)

    def test_get_post_data(self):
        form = RobokassaRecurringForm(initial={
            'InvoiceID': 1,
            'OutSum': 10,
            'param1': 'p1',
            'param2': 'p2',
        })
        data = form.get_post_data()
        self.assertIn('MerchantLogin', data)
        self.assertIn('InvoiceID', data)
        self.assertIn('OutSum', data)
        self.assertIn('SignatureValue', data)


class SuccessRedirectFormTest(DjangoTestCase):
    def test_valid_when_notification_exists(self):
        SuccessNotification.objects.create(InvId=99, OutSum='200')
        form = SuccessRedirectForm({
            'OutSum': '200',
            'InvId': '99',
            'Culture': 'ru',
            'SignatureValue': 'C553D978960059ED79159F0E858A05F6',
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_when_notification_missing(self):
        form = SuccessRedirectForm({
            'OutSum': '200',
            'InvId': '999',
            'Culture': 'ru',
            'SignatureValue': '6F26047E0EF32E58DDF92C00619315E4',
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)


class FailRedirectFormTest(DjangoTestCase):
    def test_valid_with_required_fields(self):
        form = FailRedirectForm({
            'OutSum': '100',
            'InvId': '58',
            'Culture': 'ru',
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_without_required_fields(self):
        self.assertFalse(FailRedirectForm({}).is_valid())
        form = FailRedirectForm({'OutSum': '1', 'InvId': '1'})
        self.assertFalse(form.is_valid())


class SuccessNotificationModelTest(DjangoTestCase):
    def test_create_and_str(self):
        n = SuccessNotification.objects.create(InvId=42, OutSum='123.45')
        self.assertEqual(n.InvId, 42)
        self.assertEqual(n.OutSum, '123.45')
        self.assertIn('42', str(n))
        self.assertIn('123.45', str(n))


class ViewsTest(DjangoTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_receive_result_valid_post(self):
        inv_id = 77
        from hashlib import md5
        sig_str = '100:77:%s:shpparam1=None:shpparam2=None' % (PASSWORD2)
        sig = md5(sig_str.encode('utf-8')).hexdigest().upper()
        received = []

        def handler(sender, InvId, OutSum, **kwargs):
            received.append({'InvId': InvId, 'OutSum': OutSum, 'extra': kwargs.get('extra')})

        result_received.connect(handler)
        try:
            request = self.factory.post('/', data={
                'OutSum': '100',
                'InvId': str(inv_id),
                'SignatureValue': sig,
                'shpparam1': 'None',
                'shpparam2': 'None',
            })
            response = views.receive_result(request)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content.decode(), 'OK%s' % inv_id)
            self.assertEqual(SuccessNotification.objects.filter(InvId=inv_id).count(), 1)
            self.assertEqual(len(received), 1)
            self.assertEqual(received[0]['InvId'], inv_id)
            self.assertEqual(received[0]['OutSum'], '100')
            self.assertEqual(received[0]['extra'], {'param1': 'None', 'param2': 'None'})
        finally:
            result_received.disconnect(handler)

    def test_receive_result_invalid_signature(self):
        request = self.factory.post('/', data={
            'OutSum': '100',
            'InvId': '58',
            'SignatureValue': '00000000000000000000000000000000',
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        response = views.receive_result(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), 'error: bad signature')
        self.assertEqual(SuccessNotification.objects.count(), 0)

    def test_success_view_valid(self):
        SuccessNotification.objects.create(InvId=10, OutSum='50')
        from hashlib import md5
        sig_str = '50:10:%s:shpparam1=None:shpparam2=None' % (PASSWORD1)
        sig = md5(sig_str.encode('utf-8')).hexdigest().upper()
        request = self.factory.post('/', data={
            'OutSum': '50',
            'InvId': '10',
            'Culture': 'ru',
            'SignatureValue': sig,
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        response = views.success(request)
        self.assertEqual(response.status_code, 200)

    def test_fail_view_valid_form(self):
        request = self.factory.post('/', data={
            'OutSum': '100',
            'InvId': '58',
            'Culture': 'ru',
            'shpparam1': 'None',
            'shpparam2': 'None',
        })
        response = views.fail(request)
        self.assertEqual(response.status_code, 200)
