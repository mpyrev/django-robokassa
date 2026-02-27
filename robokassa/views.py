# coding: utf-8
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render

from robokassa.conf import USE_POST
from robokassa.forms import ResultURLForm, SuccessRedirectForm, FailRedirectForm
from robokassa.models import SuccessNotification
from robokassa.signals import result_received, success_page_visited, fail_page_visited


logger = logging.getLogger(__name__)


@csrf_exempt
def receive_result(request):
    """Обработчик для ResultURL."""
    data = request.POST if USE_POST else request.GET
    logger.info(f'receive_result {data}')
    form = ResultURLForm(data)
    logger.info(f'ResultURLForm {form}')
    if form.is_valid():
        inv_id, out_sum = form.cleaned_data['InvId'], form.cleaned_data['OutSum']

        # сохраняем данные об успешном уведомлении в базе, чтобы
        # можно было выполнить дополнительную проверку на странице успешного
        # заказа
        notification = SuccessNotification.objects.create(InvId=inv_id, OutSum=out_sum)

        # дополнительные действия с заказом (например, смену его статуса) можно
        # осуществить в обработчике сигнала robokassa.signals.result_received
        result_received.send(sender=notification, InvId=inv_id, OutSum=out_sum,
                             extra=form.extra_params())
        logger.info(f'receive_result OK{inv_id}')
        return HttpResponse('OK%s' % inv_id)
    logger.error(f'receive_result bad signature')
    return HttpResponse('error: bad signature')


@csrf_exempt
def success(request, template_name='robokassa/success.html', extra_context=None,
            error_template_name='robokassa/error.html'):
    """Обработчик для SuccessURL"""

    data = request.POST if USE_POST else request.GET
    logger.info(f'receive_success {data}')
    form = SuccessRedirectForm(data)
    logger.info(f'SuccessRedirectForm {form}')
    
    if form.is_valid():
        inv_id, out_sum = form.cleaned_data['InvId'], form.cleaned_data['OutSum']

        # в случае, когда не используется строгая проверка, действия с заказом
        # можно осуществлять в обработчике сигнала robokassa.signals.success_page_visited
        success_page_visited.send(sender=form, InvId=inv_id, OutSum=out_sum,
                                  extra=form.extra_params())

        context = {'InvId': inv_id, 'OutSum': out_sum, 'form': form}
        context.update(form.extra_params())
        context.update(extra_context or {})
        logger.error(f'receive_success {template_name} {context}')
        return render(request, template_name, context=context)

    logger.error(f'receive_success error_template_name')
    return render(request, error_template_name, context={'form': form})


@csrf_exempt
def fail(request, template_name='robokassa/fail.html', extra_context=None,
         error_template_name='robokassa/error.html'):
    """Обработчик для FailURL"""

    data = request.POST if USE_POST else request.GET
    logger.info(f'receive_fail {data}')
    form = FailRedirectForm(data)
    logger.info(f'FailRedirectForm {form}')
    if form.is_valid():
        inv_id, out_sum = form.cleaned_data['InvId'], form.cleaned_data['OutSum']

        # дополнительные действия с заказом (например, смену его статуса для
        # разблокировки товара на складе) можно осуществить в обработчике
        # сигнала robokassa.signals.fail_page_visited
        fail_page_visited.send(sender=form, InvId=inv_id, OutSum=out_sum,
                               extra=form.extra_params())

        context = {'InvId': inv_id, 'OutSum': out_sum, 'form': form}
        context.update(form.extra_params())
        context.update(extra_context or {})
        logger.error(f'receive_fail {template_name} {context}')
        return render(request, template_name, context=context)

    logger.error(f'receive_fail error_template_name')
    return render(request, error_template_name, context={'form': form})

