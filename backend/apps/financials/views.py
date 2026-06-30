import csv
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdmin, IsManagerOrAdmin
from orders.models import OrderItem

from .models import DailySummary, EarningsRecord, StockExpense


class FinancialPermissionMixin:
    permission_classes = [IsManagerOrAdmin]


class AdminFinancialPermissionMixin:
    permission_classes = [IsAdmin]


def _decimal(value):
    return Decimal(str(value or 0))


def _profit_margin(revenue, expenses):
    revenue = _decimal(revenue)
    if revenue <= 0:
        return Decimal('0')
    return ((_decimal(revenue) - _decimal(expenses)) / revenue * 100).quantize(Decimal('0.1'))


def _chart_payload(labels, revenue_map, expense_map):
    revenue = [_decimal(revenue_map.get(label, 0)) for label in labels]
    expenses = [_decimal(expense_map.get(label, 0)) for label in labels]
    profit = [rev - exp for rev, exp in zip(revenue, expenses)]
    return {
        'labels': labels,
        'revenue': [float(v) for v in revenue],
        'expenses': [float(v) for v in expenses],
        'profit': [float(v) for v in profit],
    }


class DailyRevenueView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        start = today - timedelta(days=29)
        summaries = DailySummary.objects.filter(date__gte=start, date__lte=today).order_by('date')
        labels = [(start + timedelta(days=i)).strftime('%d-%b') for i in range(30)]
        revenue_map = {s.date.strftime('%d-%b'): s.total_revenue for s in summaries}
        expense_map = {s.date.strftime('%d-%b'): s.total_stock_cost for s in summaries}
        date_label_map = {(start + timedelta(days=i)): (start + timedelta(days=i)).strftime('%d-%b') for i in range(30)}
        rev_by_label = {}
        exp_by_label = {}
        for d, label in date_label_map.items():
            rev_by_label[label] = revenue_map.get(d.strftime('%d-%b'), 0)
            exp_by_label[label] = expense_map.get(d.strftime('%d-%b'), 0)
        for s in summaries:
            lbl = s.date.strftime('%d-%b')
            rev_by_label[lbl] = s.total_revenue
            exp_by_label[lbl] = s.total_stock_cost
        return Response(_chart_payload(labels, rev_by_label, exp_by_label))


class WeeklyRevenueView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        start = today - timedelta(weeks=11)
        summaries = DailySummary.objects.filter(date__gte=start)
        week_data = {}
        for s in summaries:
            week_start = s.date - timedelta(days=s.date.weekday())
            label = week_start.strftime('%d-%b')
            if label not in week_data:
                week_data[label] = {'revenue': Decimal('0'), 'expenses': Decimal('0')}
            week_data[label]['revenue'] += _decimal(s.total_revenue)
            week_data[label]['expenses'] += _decimal(s.total_stock_cost)
        labels = sorted(week_data.keys(), key=lambda x: list(week_data.keys()).index(x))[-12:]
        return Response(_chart_payload(
            labels,
            {k: week_data[k]['revenue'] for k in labels},
            {k: week_data[k]['expenses'] for k in labels},
        ))


class MonthlyRevenueView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        labels = []
        revenue_map = {}
        expense_map = {}
        for i in range(11, -1, -1):
            month = today.month - i
            year = today.year
            while month <= 0:
                month += 12
                year -= 1
            label = date(year, month, 1).strftime('%b-%Y')
            labels.append(label)
            revenue_map[label] = Decimal('0')
            expense_map[label] = Decimal('0')

        summaries = DailySummary.objects.all()
        for s in summaries:
            label = s.date.strftime('%b-%Y')
            if label in revenue_map:
                revenue_map[label] += _decimal(s.total_revenue)
                expense_map[label] += _decimal(s.total_stock_cost)

        return Response(_chart_payload(labels, revenue_map, expense_map))


class TodayFinancialView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        summary = DailySummary.objects.filter(date=today).first()
        revenue = _decimal(summary.total_revenue if summary else 0)
        expenses = _decimal(summary.total_stock_cost if summary else 0)
        profit = revenue - expenses

        best_item = (
            OrderItem.objects.filter(
                order__bill__status='paid',
                order__bill__paid_at__date=today,
            )
            .values('item_name')
            .annotate(total=Sum('line_total'), qty=Sum('quantity'))
            .order_by('-total')
            .first()
        )

        best_table = (
            EarningsRecord.objects.filter(date=today)
            .values('table_number')
            .annotate(total=Sum('total_earned'))
            .order_by('-total')
            .first()
        )

        return Response({
            'date': str(today),
            'total_orders': summary.total_orders if summary else 0,
            'total_revenue': float(revenue),
            'total_stock_cost': float(expenses),
            'gross_profit': float(profit),
            'profit_margin_percent': float(_profit_margin(revenue, expenses)),
            'cash_collection': float(summary.cash_collection if summary else 0),
            'card_collection': float(summary.card_collection if summary else 0),
            'upi_collection': float(summary.upi_collection if summary else 0),
            'avg_order_value': float(summary.avg_order_value if summary else 0),
            'best_selling_item': best_item['item_name'] if best_item else '—',
            'highest_revenue_table': f"Table {best_table['table_number']}" if best_table else '—',
        })


class PeriodSummaryView(FinancialPermissionMixin, APIView):
    def get(self, request):
        period = request.query_params.get('period', 'today')
        today = timezone.localdate()

        if period == 'today':
            start = today
        elif period == 'week':
            start = today - timedelta(days=today.weekday())
        elif period == 'month':
            start = today.replace(day=1)
        elif period == 'year':
            start = today.replace(month=1, day=1)
        else:
            start = today

        summaries = DailySummary.objects.filter(date__gte=start, date__lte=today)
        total_revenue = sum((_decimal(s.total_revenue) for s in summaries), Decimal('0'))
        total_expenses = sum((_decimal(s.total_stock_cost) for s in summaries), Decimal('0'))
        total_orders = sum((s.total_orders for s in summaries), 0)
        days = max((today - start).days + 1, 1)
        gross_profit = total_revenue - total_expenses

        return Response({
            'period': period,
            'total_revenue': float(total_revenue),
            'total_expenses': float(total_expenses),
            'gross_profit': float(gross_profit),
            'profit_margin': float(_profit_margin(total_revenue, total_expenses)),
            'total_orders': total_orders,
            'avg_daily_revenue': float(total_revenue / days),
        })


class PaymentBreakdownView(FinancialPermissionMixin, APIView):
    def get(self, request):
        period = request.query_params.get('period', 'month')
        today = timezone.localdate()
        if period == 'today':
            start = today
        elif period == 'week':
            start = today - timedelta(days=today.weekday())
        else:
            start = today.replace(day=1)

        summaries = DailySummary.objects.filter(date__gte=start, date__lte=today)
        cash = sum((_decimal(s.cash_collection) for s in summaries), Decimal('0'))
        card = sum((_decimal(s.card_collection) for s in summaries), Decimal('0'))
        upi = sum((_decimal(s.upi_collection) for s in summaries), Decimal('0'))
        total = cash + card + upi or Decimal('1')

        def pack(amount):
            amount = _decimal(amount)
            return {
                'amount': float(amount),
                'percent': float((amount / total * 100).quantize(Decimal('0.1'))),
            }

        return Response({
            'cash': pack(cash),
            'card': pack(card),
            'upi': pack(upi),
        })


class TopItemsView(FinancialPermissionMixin, APIView):
    def get(self, request):
        period = request.query_params.get('period', 'month')
        today = timezone.localdate()
        if period == 'today':
            start = today
        elif period == 'week':
            start = today - timedelta(days=today.weekday())
        else:
            start = today.replace(day=1)

        items = (
            OrderItem.objects.filter(
                order__bill__status='paid',
                order__bill__paid_at__date__gte=start,
                order__bill__paid_at__date__lte=today,
            )
            .values('item_name')
            .annotate(orders=Sum('quantity'), revenue=Sum('line_total'))
            .order_by('-revenue')[:10]
        )
        total_revenue = sum((_decimal(i['revenue']) for i in items), Decimal('0')) or Decimal('1')

        result = []
        for rank, item in enumerate(items, start=1):
            rev = _decimal(item['revenue'])
            result.append({
                'rank': rank,
                'item': item['item_name'],
                'orders': item['orders'],
                'revenue': float(rev),
                'percent_of_total': float((rev / total_revenue * 100).quantize(Decimal('0.1'))),
            })
        return Response(result)


class StockPaidView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        def sum_period(start):
            return StockExpense.objects.filter(date__gte=start, date__lte=today).aggregate(
                total=Sum('total_cost'),
            )['total'] or Decimal('0')

        recent = StockExpense.objects.select_related('product', 'purchased_by').order_by('-purchased_at')[:20]
        return Response({
            'today': float(sum_period(today)),
            'this_week': float(sum_period(week_start)),
            'this_month': float(sum_period(month_start)),
            'recent_purchases': [
                {
                    'product': e.product.name,
                    'quantity': f'{e.quantity} {e.product.unit}',
                    'cost': float(e.total_cost),
                    'date': e.date.strftime('%d-%b-%Y'),
                    'purchased_by': e.purchased_by.username,
                }
                for e in recent
            ],
        })


class StaffPerformanceView(AdminFinancialPermissionMixin, APIView):
    def get(self, request):
        period = request.query_params.get('period', 'month')
        today = timezone.localdate()
        if period == 'today':
            start = today
        elif period == 'week':
            start = today - timedelta(days=today.weekday())
        else:
            start = today.replace(day=1)

        records = (
            EarningsRecord.objects.filter(date__gte=start, date__lte=today)
            .values('waiter__username')
            .annotate(
                orders=Count('id'),
                revenue=Sum('total_earned'),
            )
            .order_by('-revenue')
        )
        result = []
        for row in records:
            orders = row['orders'] or 0
            revenue = _decimal(row['revenue'])
            result.append({
                'waiter': row['waiter__username'],
                'orders_taken': orders,
                'revenue_generated': float(revenue),
                'avg_bill': float(revenue / orders) if orders else 0,
            })
        return Response(result)


class RevenueWidgetView(FinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        today_summary = DailySummary.objects.filter(date=today).first()
        yesterday_summary = DailySummary.objects.filter(date=yesterday).first()

        today_rev = _decimal(today_summary.total_revenue if today_summary else 0)
        yesterday_rev = _decimal(yesterday_summary.total_revenue if yesterday_summary else 0)
        change_pct = Decimal('0')
        if yesterday_rev > 0:
            change_pct = ((today_rev - yesterday_rev) / yesterday_rev * 100).quantize(Decimal('0.1'))

        expenses = _decimal(today_summary.total_stock_cost if today_summary else 0)
        profit = today_rev - expenses
        cost_ratio = float((expenses / today_rev * 100).quantize(Decimal('0.1'))) if today_rev > 0 else 0

        return Response({
            'today_revenue': float(today_rev),
            'yesterday_revenue': float(yesterday_rev),
            'change_percent': float(change_pct),
            'total_orders': today_summary.total_orders if today_summary else 0,
            'gross_profit': float(profit),
            'cash_collection': float(today_summary.cash_collection if today_summary else 0),
            'card_collection': float(today_summary.card_collection if today_summary else 0),
            'upi_collection': float(today_summary.upi_collection if today_summary else 0),
            'stock_cost_ratio_percent': cost_ratio,
            'high_stock_cost_alert': cost_ratio > 40,
            'revenue_drop_alert': yesterday_rev > 0 and today_rev < yesterday_rev * Decimal('0.8'),
            'revenue_up_alert': yesterday_rev > 0 and today_rev > yesterday_rev * Decimal('1.2'),
        })


class ExportCSVView(FinancialPermissionMixin, APIView):
    def get(self, request):
        export_type = request.query_params.get('type', 'today')
        today = timezone.localdate()

        if export_type == 'month':
            start = today.replace(day=1)
            filename = f'financial_report_{today.strftime("%Y_%m")}.csv'
        else:
            start = today
            filename = f'financial_report_{today}.csv'

        summaries = DailySummary.objects.filter(date__gte=start, date__lte=today).order_by('date')
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Date', 'Orders', 'Revenue', 'Stock Cost', 'Gross Profit',
            'Cash', 'Card', 'UPI', 'Avg Order Value',
        ])
        for s in summaries:
            writer.writerow([
                s.date, s.total_orders, s.total_revenue, s.total_stock_cost,
                s.gross_profit, s.cash_collection, s.card_collection,
                s.upi_collection, s.avg_order_value,
            ])

        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class ExportPDFView(AdminFinancialPermissionMixin, APIView):
    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        summaries = DailySummary.objects.filter(date__gte=month_start, date__lte=today)
        total_revenue = sum((_decimal(s.total_revenue) for s in summaries), Decimal('0'))
        total_expenses = sum((_decimal(s.total_stock_cost) for s in summaries), Decimal('0'))

        lines = [
            'StockRoom Financial Report',
            f'Period: {month_start} to {today}',
            f'Total Revenue: {total_revenue}',
            f'Total Expenses: {total_expenses}',
            f'Gross Profit: {total_revenue - total_expenses}',
            f'Profit Margin: {_profit_margin(total_revenue, total_expenses)}%',
        ]
        content = '\n'.join(lines)
        response = HttpResponse(content, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="financial_report_{today}.pdf"'
        return response
