"""
销售订单管理模块 - 定时任务
逾期检测和自动催款
"""
from celery import shared_task
from django.utils import timezone

from .models import SalesOrder


@shared_task
def check_overdue_payments():
    """
    检测逾期付款 - 每日执行
    根据逾期天数触发不同级别的催款
    """
    today = timezone.now().date()

    # 查找逾期订单
    overdue_orders = SalesOrder.objects.filter(
        payment_due_date__lt=today,  # type: ignore
        payment_status__in=['unpaid', 'partial'],
        status__in=['confirmed', 'production', 'shipped', 'completed']
    ).select_related('customer')

    results = []
    for order in overdue_orders:
        overdue_days = (today - order.payment_due_date).days  # type: ignore

        # 根据逾期天数触发不同级别的催款
        should_remind = False
        reminder_level = None

        if overdue_days == 1:  # 逾期第1天
            should_remind = True
            reminder_level = 'gentle'  # 温馨提醒
        elif overdue_days == 7:  # 逾期第7天
            should_remind = True
            reminder_level = 'normal'  # 正常催款
        elif overdue_days == 15:  # 逾期第15天
            should_remind = True
            reminder_level = 'urgent'  # 紧急催款
        elif overdue_days == 30:  # 逾期第30天
            should_remind = True
            reminder_level = 'final'  # 最后通牒
        elif overdue_days > 30 and overdue_days % 7 == 0:  # 之后每周一次
            should_remind = True
            reminder_level = 'periodic'  # 定期催款

        if should_remind:
            # 创建催款记录
            create_payment_reminder.delay(  # type: ignore
                order_id=order.id,  # type: ignore
                reminder_level=reminder_level,
                overdue_days=overdue_days
            )

        results.append({
            'order_no': order.order_no,
            'overdue_days': overdue_days,
            'unpaid_amount': str(order.unpaid_amount),
        })

    return {'checked': len(results), 'results': results}


@shared_task
def create_payment_reminder(order_id, reminder_level, overdue_days):
    """创建催款记录"""
    from .models import SalesOrder, PaymentReminder

    try:
        order = SalesOrder.objects.get(id=order_id)
    except SalesOrder.DoesNotExist:
        return None

    # 催款内容模板
    templates = {
        'gentle': f'尊敬的客户，您的订单{order.order_no}已逾期{overdue_days}天，应付金额{order.unpaid_amount}元，请及时安排付款。',
        'normal': f'尊敬的客户，您的订单{order.order_no}已逾期{overdue_days}天，应付金额{order.unpaid_amount}元，请尽快安排付款，以免影响后续合作。',
        'urgent': f'【紧急】尊敬的客户，您的订单{order.order_no}已逾期{overdue_days}天，应付金额{order.unpaid_amount}元，请立即安排付款！',
        'final': f'【最后通牒】尊敬的客户，您的订单{order.order_no}已逾期{overdue_days}天，应付金额{order.unpaid_amount}元，如不及时付款，我们将采取法律手段追讨。',
        'periodic': f'尊敬的客户，您的订单{order.order_no}已逾期{overdue_days}天，应付金额{order.unpaid_amount}元，请尽快处理。',
    }

    reminder = PaymentReminder.objects.create(
        sales_order=order,
        customer=order.customer,
        reminder_type='auto',
        reminder_method='sms',  # 默认短信
        amount_due=order.unpaid_amount,
        overdue_days=overdue_days,
        content=templates.get(reminder_level, templates['periodic']),
        tenant_id=order.tenant_id
    )

    # TODO: 实际发送短信/邮件
    # send_sms.delay(reminder.id)

    return reminder.id  # type: ignore


@shared_task
def update_payment_status():
    """
    更新订单付款状态 - 每日执行
    根据已付金额自动更新付款状态
    """
    orders = SalesOrder.objects.filter(
        status__in=['confirmed', 'production', 'shipped', 'completed']
    )

    updated_count = 0
    for order in orders:
        old_status = order.payment_status

        if order.paid_amount <= 0:
            new_status = 'unpaid'
        elif order.paid_amount >= order.total_amount:
            new_status = 'paid'
        else:
            new_status = 'partial'

        if old_status != new_status:
            order.payment_status = new_status
            order.save(update_fields=['payment_status', 'updated_at'])
            updated_count += 1

    return {'updated': updated_count}